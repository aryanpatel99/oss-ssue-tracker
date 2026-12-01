import os
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional, Tuple
import requests

logger = logging.getLogger("cncf_tracker")

# Per-platform message size limits (characters).
DISCORD_LIMIT = 2000
SLACK_LIMIT = 3500
TELEGRAM_LIMIT = 4096

# Forget issues we have not seen for this long, so the state file stays small.
SEEN_RETENTION_DAYS = 60


def load_seen(state_path: str) -> Optional[Dict[str, str]]:
    """Returns {issue_url: first_seen_iso}, or None if no state file exists yet."""
    if not os.path.exists(state_path):
        return None
    try:
        with open(state_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError) as e:
        logger.warning(f"Could not read {state_path} ({e}); treating as empty.")
        return {}


def save_seen(state_path: str, seen: Dict[str, str]) -> None:
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(seen, f, indent=0, sort_keys=True)
        f.write("\n")


def select_new_issues(
    issues: List[Dict[str, Any]],
    seen: Optional[Dict[str, str]],
    now: Optional[datetime] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """
    Splits out issues not notified before and returns (new_issues, updated_seen).
    On the very first run (seen is None) every issue is recorded but none are
    returned, so the first notification is not a dump of the whole backlog.
    """
    now = now or datetime.now(timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    first_run = seen is None
    seen = dict(seen or {})

    new_issues = []
    for iss in issues:
        url = iss.get("url")
        if not url:
            continue
        if url not in seen:
            seen[url] = now_iso
            if not first_run:
                new_issues.append(iss)

    cutoff = (now - timedelta(days=SEEN_RETENTION_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    current_urls = {iss.get("url") for iss in issues}
    seen = {u: t for u, t in seen.items() if u in current_urls or t >= cutoff}
    return new_issues, seen


def chunk_lines(header: str, lines: List[str], limit: int) -> List[str]:
    """Packs lines into messages no longer than limit characters."""
    messages = []
    current = header
    for line in lines:
        if len(line) > limit - len(header) - 1:
            line = line[: limit - len(header) - 2] + "…"
        candidate = f"{current}\n{line}"
        if len(candidate) > limit:
            messages.append(current)
            current = f"{header}\n{line}"
        else:
            current = candidate
    if current != header:
        messages.append(current)
    return messages


class Notifier:
    """Dispatches alerts to Discord, Telegram, or Slack webhooks."""

    def __init__(self):
        self.discord_webhook = os.environ.get("DISCORD_WEBHOOK_URL")
        self.slack_webhook = os.environ.get("SLACK_WEBHOOK_URL")
        self.tg_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
        self.tg_chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    def is_configured(self) -> bool:
        return bool(self.discord_webhook or self.slack_webhook or (self.tg_bot_token and self.tg_chat_id))

    def _post(self, name: str, url: str, payload: Dict[str, Any]) -> bool:
        try:
            resp = requests.post(url, json=payload, timeout=10)
        except requests.RequestException as e:
            logger.error(f"{name} notification error: {e}")
            return False
        if resp.status_code >= 300:
            logger.error(f"{name} notification failed: HTTP {resp.status_code} {resp.text[:200]}")
            return False
        return True

    def notify(self, issues: List[Dict[str, Any]]) -> None:
        """Sends the given (already de-duplicated) new issues to every configured channel."""
        if not self.is_configured():
            logger.warning(
                "No notification channel configured (set DISCORD_WEBHOOK_URL, SLACK_WEBHOOK_URL "
                "or TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID). Skipping notifications."
            )
            return
        if not issues:
            logger.info("No new issues since the last run; nothing to notify.")
            return

        header = f"{len(issues)} new open-source issue(s):"
        lines = [
            f"- [{iss.get('source', '')}] {iss['repo']}#{iss['number']} {iss['title']} <{iss['url']}>"
            for iss in issues
        ]

        if self.discord_webhook:
            for msg in chunk_lines(header, lines, DISCORD_LIMIT):
                self._post("Discord", self.discord_webhook, {"content": msg})

        if self.slack_webhook:
            for msg in chunk_lines(header, lines, SLACK_LIMIT):
                self._post("Slack", self.slack_webhook, {"text": msg})

        if self.tg_bot_token and self.tg_chat_id:
            url = f"https://api.telegram.org/bot{self.tg_bot_token}/sendMessage"
            for msg in chunk_lines(header, lines, TELEGRAM_LIMIT):
                self._post("Telegram", url, {
                    "chat_id": self.tg_chat_id,
                    "text": msg,
                    "disable_web_page_preview": True,
                })

        logger.info(f"Notified about {len(issues)} new issue(s).")
