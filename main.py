#!/usr/bin/env python3
"""
CNCF, ASWF & YC Startup Issue Tracker
Scans CNCF, ASWF, and high-growth YC open-source startups for open issues
with active discussions, unassigned status, and no linked pull requests.
"""

import os
import sys
import argparse
import logging
from typing import Optional, Union, Dict, Any
import yaml

from tracker.github_client import GitHubClient
from tracker.clotributor_client import ClotributorClient
from tracker.lfx_client import LFXClient
from tracker.renderer import MarkdownRenderer
from tracker.notifier import Notifier, load_seen, save_seen, select_new_issues

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("cncf_tracker")


def load_config(config_path: str) -> dict:
    """Loads configuration from YAML file."""
    if not os.path.exists(config_path):
        logger.error(f"Configuration file not found: {config_path}")
        sys.exit(1)
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_source_days_back(
    settings: dict,
    override_days: Optional[Union[int, float]] = None,
    override_hours: Optional[Union[int, float]] = None,
) -> Dict[str, float]:
    """Resolves tailored lookback window in days for each source."""
    if override_hours is not None:
        val = float(override_hours) / 24.0
        return {"cncf": val, "aswf": val, "lfx": val, "gsoc": val, "startup": val, "default": val}
    elif override_days is not None:
        val = float(override_days)
        return {"cncf": val, "aswf": val, "lfx": val, "gsoc": val, "startup": val, "default": val}
    else:
        default_days = float(settings.get("days_back", 7))
        return {
            "cncf": float(settings.get("cncf_days_back", 14)),
            "aswf": float(settings.get("aswf_days_back", 14)),
            "lfx": float(settings.get("lfx_days_back", 30)),
            "gsoc": float(settings.get("gsoc_days_back", 14)),
            "startup": float(settings.get("startup_days_back", 7)),
            "default": default_days,
        }


def cleanup_old_reports(reports_dir: str, retention_days: int = 30) -> None:
    """Removes report files older than retention_days."""
    if not os.path.isdir(reports_dir):
        return
    from datetime import datetime, timedelta
    cutoff = datetime.now() - timedelta(days=retention_days)
    for filename in os.listdir(reports_dir):
        if not filename.endswith(".md"):
            continue
        try:
            date_str = filename.replace(".md", "")
            file_date = datetime.strptime(date_str, "%Y-%m-%d")
            if file_date < cutoff:
                filepath = os.path.join(reports_dir, filename)
                os.remove(filepath)
                logger.info(f"Removed old report: {filename}")
        except ValueError:
            continue


def main():
    parser = argparse.ArgumentParser(
        description="Tracks CNCF, ASWF, and YC open source startup issues with active discussions and no PRs."
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config.yaml (default: config.yaml)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Lookback window in days (overrides config days_back)",
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=None,
        help="Lookback window in hours (overrides --days and config days_back)",
    )
    parser.add_argument(
        "--token",
        type=str,
        default=None,
        help="GitHub Personal Access Token (defaults to GITHUB_TOKEN env)",
    )
    parser.add_argument(
        "--update-readme",
        action="store_true",
        help="Update root README.md with latest issues table",
    )
    parser.add_argument(
        "--update-html",
        action="store_true",
        default=True,
        help="Update root index.html with interactive issue dashboard (default: True)",
    )
    parser.add_argument(
        "--no-html",
        dest="update_html",
        action="store_false",
        help="Do not update index.html",
    )
    parser.add_argument(
        "--save-report",
        action="store_true",
        default=True,
        help="Save report to reports/YYYY-MM-DD.md (default: True)",
    )
    parser.add_argument(
        "--no-report",
        dest="save_report",
        action="store_false",
        help="Do not save markdown report file",
    )
    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Directory to store daily archive digests (default: reports)",
    )
    parser.add_argument(
        "--notify",
        action="store_true",
        help="Dispatch notifications via configured webhooks",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and display issues to stdout without writing files",
    )

    args = parser.parse_args()

    project_root = os.path.dirname(os.path.abspath(__file__))
    config_path = (
        args.config
        if os.path.isabs(args.config)
        else os.path.join(project_root, args.config)
    )

    # Load configuration
    config = load_config(config_path)
    settings = config.get("settings", {})
    foundations = settings.get("foundations", [
        {"id": "cncf", "name": "CNCF"},
        {"id": "aswf", "name": "ASWF"},
    ])
    cncf_projects = config.get("cncf_projects", [])
    aswf_projects = config.get("aswf_projects", [])
    lfx_projects = config.get("lfx_projects", [])
    gsoc_projects = config.get("gsoc_projects", [])
    startup_projects = config.get("startup_projects", [])
    target_labels = config.get("target_labels", [])

    source_days = resolve_source_days_back(settings, override_days=args.days, override_hours=args.hours)
    days_back = source_days["default"]

    min_comments = settings.get("min_comments", 1)
    max_comments = settings.get("max_comments", 6)
    require_unassigned = settings.get("require_unassigned", True)
    require_no_linked_prs = settings.get("require_no_linked_prs", True)
    batch_size = settings.get("github_search_batch_size", 5)
    # Same "not yet claimed" rules for every GitHub-searched source. Foundation
    # good-first-issues often have no comments yet, so their minimum is separate.
    claim_filters = {
        "min_comments": settings.get("foundation_min_comments", 0),
        "max_comments": max_comments,
        "require_unassigned": require_unassigned,
        "require_no_linked_prs": require_no_linked_prs,
    }

    all_issues = []
    seen_urls = set()

    # 1. Fetch Foundation issues from Clotributor (verified has_linked_prs: false)
    clotributor = ClotributorClient()
    for f in foundations:
        f_id = f.get("id") if isinstance(f, dict) else str(f)
        f_name = f.get("name", f_id.upper()) if isinstance(f, dict) else f_id.upper()
        f_days = source_days.get(f_id.lower(), days_back)
        logger.info(f"Fetching {f_name} issues from Clotributor API (past {int(f_days)}d, no linked PRs)...")
        foundation_issues = clotributor.fetch_recent_issues(
            foundation=f_id,
            days_back=f_days,
            require_no_linked_prs=require_no_linked_prs,
        )
        for iss in foundation_issues:
            url = iss.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_issues.append(iss)

    # 2. Fetch YC & Emerging Startup issues from GitHub API
    logger.info(f"Fetching YC & Emerging Open-Source Startup issues from GitHub (past {int(source_days['startup'])}d)...")
    github_client = GitHubClient(token=args.token)
    startup_issues = github_client.fetch_startup_issues(
        startup_projects=startup_projects,
        days_back=source_days["startup"],
        min_comments=min_comments,
        max_comments=max_comments,
        require_unassigned=require_unassigned,
        require_no_linked_prs=require_no_linked_prs,
        batch_size=batch_size,
    )
    for iss in startup_issues:
        url = iss.get("url")
        if url and url not in seen_urls:
            seen_urls.add(url)
            all_issues.append(iss)

    # 3. Supplement with direct CNCF GitHub search
    if cncf_projects:
        logger.info(f"Checking direct CNCF repositories on GitHub (past {int(source_days['cncf'])}d)...")
        cncf_gh_issues = github_client.fetch_cncf_issues(
            cncf_projects=cncf_projects,
            target_labels=target_labels,
            days_back=source_days["cncf"],
            batch_size=batch_size,
            **claim_filters,
        )
        for iss in cncf_gh_issues:
            url = iss.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_issues.append(iss)

    # 4. Supplement with direct ASWF GitHub search
    if aswf_projects:
        logger.info(f"Checking direct ASWF repositories on GitHub (past {int(source_days['aswf'])}d)...")
        aswf_gh_issues = github_client.fetch_aswf_issues(
            aswf_projects=aswf_projects,
            target_labels=target_labels,
            days_back=source_days["aswf"],
            batch_size=batch_size,
            **claim_filters,
        )
        for iss in aswf_gh_issues:
            url = iss.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_issues.append(iss)

    # 5. Fetch GSoC organization issues from GitHub
    if gsoc_projects:
        logger.info(f"Checking GSoC organization repositories on GitHub (past {int(source_days['gsoc'])}d)...")
        gsoc_gh_issues = github_client.fetch_gsoc_issues(
            gsoc_projects=gsoc_projects,
            target_labels=config.get("gsoc_target_labels", target_labels),
            days_back=source_days["gsoc"],
            batch_size=batch_size,
            **claim_filters,
        )
        for iss in gsoc_gh_issues:
            url = iss.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_issues.append(iss)

    # Discover current LFX repositories from the official API. These are
    # project records, not GitHub issues, so do not render them as issue cards.
    logger.info("Discovering current LFX Mentorship repositories from official API...")
    lfx_client = LFXClient()
    lfx_api_projects = lfx_client.fetch_mentorship_projects(active_only=True)
    lfx_repositories = {p["repo"].lower(): p for p in lfx_projects if p.get("repo")}
    for project in lfx_api_projects:
        repo = project.get("repo", "")
        if repo and repo != "LFX-Mentorship" and "/" in repo:
            lfx_repositories.setdefault(repo.lower(), {
                "repo": repo,
                "language": project.get("language", "Unknown"),
            })
    lfx_projects = list(lfx_repositories.values())

    # Supplement with direct LFX GitHub search
    if lfx_projects:
        logger.info(f"Checking direct LFX repositories on GitHub (past {int(source_days['lfx'])}d)...")
        lfx_gh_issues = github_client.fetch_lfx_issues(
            lfx_projects=lfx_projects,
            target_labels=config.get("lfx_target_labels", target_labels),
            days_back=source_days["lfx"],
            batch_size=batch_size,
            **claim_filters,
        )
        for iss in lfx_gh_issues:
            url = iss.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_issues.append(iss)

    logger.info(f"Total deduplicated issues found across all sources: {len(all_issues)}")

    # Initialize Renderer
    renderer = MarkdownRenderer(issues=all_issues, days_back=days_back, hours=args.hours)

    if args.dry_run:
        print("\n" + "=" * 60)
        print("Rendered Issues Table Preview")
        print("=" * 60 + "\n")
        print(renderer.render_body())
        return

    # Clean up old reports (keep last 30 days)
    reports_dir_path = (
        args.reports_dir
        if os.path.isabs(args.reports_dir)
        else os.path.join(project_root, args.reports_dir)
    )
    cleanup_old_reports(reports_dir_path, retention_days=30)

    # Save daily digest archive
    if args.save_report:
        reports_dir = (
            args.reports_dir
            if os.path.isabs(args.reports_dir)
            else os.path.join(project_root, args.reports_dir)
        )
        os.makedirs(reports_dir, exist_ok=True)
        report_filename = f"{renderer.date_str}.md"
        report_path = os.path.join(reports_dir, report_filename)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(renderer.render_daily_report())
        logger.info(f"Daily digest saved to: {report_path}")

    # Update README.md
    if args.update_readme:
        readme_path = os.path.join(project_root, "README.md")
        if os.path.exists(readme_path):
            updated = renderer.update_readme(readme_path)
            if updated:
                logger.info(f"Updated issues table in {readme_path}")
            else:
                logger.warning(f"Failed to update {readme_path}")
        else:
            logger.warning(f"{readme_path} not found. Skipped updating README.")

    # Update index.html
    if args.update_html:
        html_path = os.path.join(project_root, "index.html")
        if renderer.update_html(html_path):
            logger.info(f"Updated interactive HTML dashboard in {html_path}")
        else:
            logger.warning(f"Failed to update {html_path}")

    # Send notifications
    if args.notify:
        notifier = Notifier()
        state_path = os.path.join(project_root, "seen_issues.json")
        seen = load_seen(state_path)
        new_issues, updated_seen = select_new_issues(all_issues, seen)
        if seen is None:
            logger.info(
                f"First notification run: recorded {len(updated_seen)} existing issues "
                "without sending; later runs notify only new ones."
            )
        notifier.notify(issues=new_issues)
        save_seen(state_path, updated_seen)

    logger.info(f"Completed! Processed {len(all_issues)} issues.")


if __name__ == "__main__":
    main()
