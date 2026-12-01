import os
import time
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, Union
import requests

logger = logging.getLogger("cncf_tracker")


class GitHubClient:
    """Client to query GitHub Search API for CNCF and YC/OSS startup issues."""

    BASE_URL = "https://api.github.com"
    MAX_SECONDARY_RETRIES = 3
    MAX_SECONDARY_DELAY = 120  # seconds; keeps one run from stalling for many minutes
    PER_PAGE = 100
    MAX_PAGES = 3

    def __init__(self, token: Optional[str] = None):
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "User-Agent": "CNCF-Startup-Issue-Tracker",
        })
        self._secondary_rate_limited = False
        if self.token:
            self.session.headers["Authorization"] = f"Bearer {self.token}"
            logger.info("GitHubClient initialized with authentication token.")
        else:
            logger.warning(
                "No GITHUB_TOKEN provided. Operating under unauthenticated rate limits (10 search req/min)."
            )

    def _handle_rate_limit(self, response: requests.Response) -> None:
        """Inspect headers and wait if rate limit is reached."""
        remaining = response.headers.get("x-ratelimit-remaining")
        reset_time = response.headers.get("x-ratelimit-reset")

        if remaining is not None and int(remaining) == 0:
            if reset_time:
                wait_seconds = max(int(reset_time) - int(time.time()) + 2, 5)
                logger.warning(
                    f"Rate limit reached. Waiting {wait_seconds} seconds until reset..."
                )
                time.sleep(wait_seconds)

    @staticmethod
    def _is_secondary_rate_limit(response: requests.Response) -> bool:
        """Returns whether a response reports GitHub's secondary limit."""
        return (
            response.status_code in (403, 429)
            and "secondary rate limit" in response.text.lower()
        )

    @classmethod
    def _secondary_retry_delay(cls, response: requests.Response, attempt: int) -> int:
        """Calculates GitHub's requested cooldown with exponential backoff."""
        retry_after = response.headers.get("retry-after")
        if retry_after:
            try:
                base_delay = max(int(retry_after), 1)
            except ValueError:
                base_delay = 60
        else:
            remaining = response.headers.get("x-ratelimit-remaining")
            reset_time = response.headers.get("x-ratelimit-reset")
            if remaining == "0" and reset_time:
                try:
                    base_delay = max(int(reset_time) - int(time.time()) + 2, 1)
                except ValueError:
                    base_delay = 60
            else:
                base_delay = 60
        return min(base_delay * (2 ** attempt), cls.MAX_SECONDARY_DELAY)

    def search_issues(self, query: str, max_pages: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Executes a search query against GitHub Search API, following result
        pages until they run out or max_pages is reached.
        """
        max_pages = max_pages or self.MAX_PAGES
        results: List[Dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            items = self._search_page(query, page)
            results.extend(items)
            if len(items) < self.PER_PAGE:
                break
            time.sleep(2)
        return results

    def _search_page(self, query: str, page: int) -> List[Dict[str, Any]]:
        """Fetches a single page of search results."""
        if self._secondary_rate_limited:
            logger.warning("Skipping GitHub search because this run is rate limited.")
            return []

        url = f"{self.BASE_URL}/search/issues"
        params = {
            "q": query,
            "sort": "created",
            "order": "desc",
            "per_page": self.PER_PAGE,
            "page": page,
        }

        for attempt in range(self.MAX_SECONDARY_RETRIES + 1):
            try:
                resp = self.session.get(url, params=params, timeout=15)

                if resp.status_code == 200:
                    return resp.json().get("items", [])
                if self._is_secondary_rate_limit(resp):
                    if attempt == self.MAX_SECONDARY_RETRIES:
                        self._secondary_rate_limited = True
                        logger.error(
                            "GitHub secondary rate limit persisted after %s retries; "
                            "skipping remaining GitHub searches in this run.",
                            self.MAX_SECONDARY_RETRIES,
                        )
                        return []
                    delay = self._secondary_retry_delay(resp, attempt)
                    logger.warning(
                        "GitHub secondary rate limit reached. Retrying in %s seconds "
                        "(attempt %s/%s).",
                        delay,
                        attempt + 1,
                        self.MAX_SECONDARY_RETRIES,
                    )
                    time.sleep(delay)
                    continue
                self._handle_rate_limit(resp)
                if resp.status_code == 403:
                    logger.error(f"GitHub API 403 Forbidden: {resp.text}")
                elif resp.status_code == 422:
                    logger.error(f"GitHub API 422 Unprocessable Query: {query} -> {resp.text}")
                else:
                    logger.error(f"GitHub API returned {resp.status_code}: {resp.text}")
                return []
            except requests.RequestException as e:
                logger.error(f"Network error querying GitHub API: {e}")
                return []

        return []

    @staticmethod
    def _claim_filters(
        min_comments: Optional[int],
        max_comments: Optional[int],
        require_unassigned: bool,
        require_no_linked_prs: bool,
    ) -> str:
        """Builds the search qualifiers that drop issues someone has already claimed."""
        parts = []
        if require_unassigned:
            parts.append("no:assignee")
        if require_no_linked_prs:
            parts.append("-linked:pr")
        if min_comments is not None and max_comments is not None:
            parts.append(f"comments:{min_comments}..{max_comments}")
        elif max_comments is not None:
            parts.append(f"comments:<={max_comments}")
        elif min_comments is not None:
            parts.append(f"comments:>={min_comments}")
        return "".join(f"{p} " for p in parts)

    def fetch_startup_issues(
        self,
        startup_projects: List[Dict[str, Any]],
        days_back: Union[int, float] = 7,
        min_comments: int = 1,
        max_comments: int = 6,
        require_unassigned: bool = True,
        require_no_linked_prs: bool = True,
        batch_size: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Fetches issues from YC / OSS startups with active discussion (1-6 comments),
        unassigned, and without an open PR.
        """
        since_time = datetime.now(timezone.utc) - timedelta(days=days_back)
        since_iso = since_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        repo_metadata = {
            proj["repo"].lower(): {
                "company": proj.get("company", proj["repo"]),
                "language": proj.get("language", "Unknown"),
            }
            for proj in startup_projects
        }

        all_repos = [p["repo"] for p in startup_projects]
        collected = []
        seen_urls = set()

        assignee_filter = "no:assignee " if require_unassigned else ""
        comments_filter = f"comments:{min_comments}..{max_comments} "
        linked_pr_filter = "-linked:pr " if require_no_linked_prs else ""

        window_display = (
            f"{int(days_back * 24)}h"
            if (isinstance(days_back, float) and not days_back.is_integer()) or days_back < 1
            else f"{int(days_back)}d"
        )
        logger.info(
            f"Querying {len(all_repos)} YC/OSS startups (past {window_display}, {min_comments}-{max_comments} comments, unassigned)..."
        )

        for i in range(0, len(all_repos), batch_size):
            chunk = all_repos[i : i + batch_size]
            repo_filter = " ".join([f"repo:{r}" for r in chunk])

            # Query: repo:a repo:b is:issue is:open no:assignee comments:1..6 created:>=ISO
            query = (
                f"{repo_filter} is:issue is:open {assignee_filter}{comments_filter}"
                f"{linked_pr_filter}created:>={since_iso}"
            )
            items = self.search_issues(query)

            for item in items:
                # Ensure it's not a PR
                if item.get("pull_request") is not None:
                    continue

                html_url = item.get("html_url", "")
                if not html_url or html_url in seen_urls:
                    continue

                # Ensure unassigned
                if require_unassigned and item.get("assignees"):
                    continue

                parts = html_url.split("/")
                if len(parts) < 5:
                    continue
                owner = parts[3]
                repo_name = parts[4]
                full_repo = f"{owner}/{repo_name}"

                issue_num = item.get("number")

                seen_urls.add(html_url)
                meta = repo_metadata.get(
                    full_repo.lower(),
                    {"company": full_repo, "language": "Multi"},
                )

                item_labels = [lbl.get("name", "") for lbl in item.get("labels", [])]

                collected.append({
                    "id": item["id"],
                    "source": "Startup",
                    "company": meta["company"],
                    "repo": full_repo,
                    "number": issue_num,
                    "title": item.get("title", ""),
                    "url": html_url,
                    "language": meta["language"],
                    "labels": item_labels,
                    "created_at": item.get("created_at"),
                    "comments": item.get("comments", 0),
                })

            time.sleep(1.5)

        logger.info(f"Found {len(collected)} qualifying YC/startup issues with active discussions.")
        return collected

    def fetch_foundation_issues(
        self,
        projects: List[Dict[str, Any]],
        target_labels: List[str],
        source: str = "CNCF",
        default_language: str = "Go",
        days_back: Union[int, float] = 7,
        batch_size: int = 6,
        min_comments: Optional[int] = None,
        max_comments: Optional[int] = None,
        require_unassigned: bool = True,
        require_no_linked_prs: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Fetches newcomer & mentorship issues from foundation repos (CNCF, ASWF, etc.) via GitHub API.
        Applies the same open / unassigned / no-linked-PR / comment-range rules as startups,
        so already-claimed issues never reach the dashboard.
        """
        since_time = datetime.now(timezone.utc) - timedelta(days=days_back)
        since_iso = since_time.strftime("%Y-%m-%dT%H:%M:%SZ")

        repo_metadata = {
            p["repo"].lower(): {
                "repo": p["repo"],
                "language": p.get("language", default_language),
            }
            for p in projects
        }

        all_repos = [p["repo"] for p in projects]
        collected = []
        seen_urls = set()

        lower_target_labels = [l.lower() for l in target_labels]

        for i in range(0, len(all_repos), batch_size):
            chunk = all_repos[i : i + batch_size]
            repo_filter = " ".join([f"repo:{r}" for r in chunk])
            query = (
                f"{repo_filter} is:issue is:open "
                f"{self._claim_filters(min_comments, max_comments, require_unassigned, require_no_linked_prs)}"
                f"created:>={since_iso}"
            )

            items = self.search_issues(query)
            for item in items:
                if item.get("pull_request") is not None:
                    continue

                html_url = item.get("html_url", "")
                if not html_url or html_url in seen_urls:
                    continue

                if require_unassigned and (item.get("assignees") or item.get("assignee")):
                    continue

                item_labels = [lbl.get("name", "") for lbl in item.get("labels", [])]
                item_labels_lower = [lbl.lower() for lbl in item_labels]

                # Match labels
                is_match = False
                for target_lbl in lower_target_labels:
                    if any(target_lbl in ilbl for ilbl in item_labels_lower):
                        is_match = True
                        break

                parts = html_url.split("/")
                full_repo = f"{parts[3]}/{parts[4]}" if len(parts) >= 5 else ""

                if full_repo.lower() in ("cncf/mentoring", "academysoftwarefoundation/tac"):
                    is_match = True

                if is_match:
                    seen_urls.add(html_url)
                    meta = repo_metadata.get(
                        full_repo.lower(),
                        {"repo": full_repo, "language": default_language},
                    )
                    collected.append({
                        "id": item["id"],
                        "source": source,
                        "company": full_repo,
                        "repo": full_repo,
                        "number": item.get("number"),
                        "title": item.get("title", ""),
                        "url": html_url,
                        "language": meta["language"],
                        "labels": item_labels,
                        "created_at": item.get("created_at"),
                        "comments": item.get("comments", 0),
                    })

            time.sleep(1.5)

        return collected

    def fetch_cncf_issues(
        self,
        cncf_projects: List[Dict[str, Any]],
        target_labels: List[str],
        days_back: Union[int, float] = 7,
        batch_size: int = 6,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        """Fetches newcomer & mentorship issues from CNCF repos via GitHub API."""
        return self.fetch_foundation_issues(
            projects=cncf_projects,
            target_labels=target_labels,
            source="CNCF",
            default_language="Go",
            days_back=days_back,
            batch_size=batch_size,
            **filters,
        )

    def fetch_aswf_issues(
        self,
        aswf_projects: List[Dict[str, Any]],
        target_labels: List[str],
        days_back: Union[int, float] = 7,
        batch_size: int = 6,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        """Fetches newcomer & mentorship issues from ASWF repos via GitHub API."""
        return self.fetch_foundation_issues(
            projects=aswf_projects,
            target_labels=target_labels,
            source="ASWF",
            default_language="C++",
            days_back=days_back,
            batch_size=batch_size,
            **filters,
        )

    def fetch_gsoc_issues(
        self,
        gsoc_projects: List[Dict[str, Any]],
        target_labels: List[str],
        days_back: Union[int, float] = 14,
        batch_size: int = 6,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        """Fetches newcomer & mentorship issues from GSoC organization repos via GitHub API."""
        return self.fetch_foundation_issues(
            projects=gsoc_projects,
            target_labels=target_labels,
            source="GSoC",
            default_language="Python",
            days_back=days_back,
            batch_size=batch_size,
            **filters,
        )

    def fetch_lfx_issues(
        self,
        lfx_projects: List[Dict[str, Any]],
        target_labels: List[str],
        days_back: Union[int, float] = 7,
        batch_size: int = 6,
        **filters: Any,
    ) -> List[Dict[str, Any]]:
        """Fetches newcomer & mentorship issues from LFX repos via GitHub API."""
        return self.fetch_foundation_issues(
            projects=lfx_projects,
            target_labels=target_labels,
            source="LFX",
            default_language="Go",
            days_back=days_back,
            batch_size=batch_size,
            **filters,
        )

    # GitHub rejects search queries longer than 256 characters.
    MAX_QUERY_LENGTH = 256

    @staticmethod
    def _label_qualifier(labels: List[str]) -> str:
        """label:"a","b" matches issues carrying ANY of the labels."""
        if not labels:
            return ""
        return "label:" + ",".join(f'"{l}"' for l in labels) + " "

    @classmethod
    def batch_orgs_by_length(cls, orgs: List[str], fixed_part: str) -> List[List[str]]:
        """Groups org logins so each `org:a org:b ... <fixed_part>` query fits GitHub's length limit."""
        budget = cls.MAX_QUERY_LENGTH - len(fixed_part)
        batches: List[List[str]] = []
        current: List[str] = []
        used = 0
        for org in orgs:
            cost = len(f"org:{org} ")
            if current and used + cost > budget:
                batches.append(current)
                current, used = [], 0
            current.append(org)
            used += cost
        if current:
            batches.append(current)
        return batches

    def fetch_org_issues(
        self,
        orgs: List[Dict[str, Any]],
        target_labels: List[str],
        source: str = "NST",
        days_back: Union[int, float] = 14,
        min_comments: Optional[int] = None,
        max_comments: Optional[int] = None,
        require_unassigned: bool = True,
        require_no_linked_prs: bool = True,
        pause_seconds: float = 3.0,
    ) -> List[Dict[str, Any]]:
        """
        Searches whole GitHub organisations (not single repos) for beginner-labelled,
        unclaimed issues. Labels go into the query itself, which keeps each search
        cheap for GitHub and avoids its secondary rate limit.
        """
        since_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")
        meta = {o["org"].lower(): o for o in orgs if o.get("org")}
        fixed = (
            "is:issue is:open "
            f"{self._claim_filters(min_comments, max_comments, require_unassigned, require_no_linked_prs)}"
            f"{self._label_qualifier(target_labels)}"
            f"created:>={since_date}"
        )
        batches = self.batch_orgs_by_length([o["org"] for o in orgs if o.get("org")], fixed)
        logger.info(f"Querying {len(meta)} {source} organisations in {len(batches)} searches (past {since_date})...")

        collected: List[Dict[str, Any]] = []
        seen_urls = set()
        for batch in batches:
            query = " ".join(f"org:{o}" for o in batch) + " " + fixed
            for item in self.search_issues(query):
                if item.get("pull_request") is not None:
                    continue
                html_url = item.get("html_url", "")
                if not html_url or html_url in seen_urls:
                    continue
                if require_unassigned and (item.get("assignees") or item.get("assignee")):
                    continue
                parts = html_url.split("/")
                if len(parts) < 5:
                    continue
                full_repo = f"{parts[3]}/{parts[4]}"
                org_meta = meta.get(parts[3].lower(), {})
                seen_urls.add(html_url)
                collected.append({
                    "id": item["id"],
                    "source": source,
                    "company": org_meta.get("name", parts[3]),
                    "repo": full_repo,
                    "number": item.get("number"),
                    "title": item.get("title", ""),
                    "url": html_url,
                    "language": "Multi",
                    "labels": [lbl.get("name", "") for lbl in item.get("labels", [])],
                    "created_at": item.get("created_at"),
                    "comments": item.get("comments", 0),
                    "nst_contributors": org_meta.get("nst_contributors", 0),
                })
            time.sleep(pause_seconds)

        logger.info(f"Found {len(collected)} qualifying {source} organisation issues.")
        return collected
