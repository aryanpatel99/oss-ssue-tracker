import json
import re
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from tracker.github_client import GitHubClient
from tracker.html_renderer import generate_html_page
from tracker.notifier import (
    DISCORD_LIMIT,
    Notifier,
    chunk_lines,
    select_new_issues,
)


def issue(n, **extra):
    data = {
        "id": n,
        "source": "CNCF",
        "repo": "example/repo",
        "number": n,
        "title": f"Issue {n}",
        "url": f"https://github.com/example/repo/issues/{n}",
        "language": "Go",
        "labels": ["good first issue"],
        "created_at": "2026-11-30T12:00:00Z",
        "comments": 1,
    }
    data.update(extra)
    return data


class TestNotifyOnlyNew(unittest.TestCase):
    NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)

    def test_first_run_records_everything_and_sends_nothing(self):
        new, seen = select_new_issues([issue(1), issue(2)], None, now=self.NOW)
        self.assertEqual(new, [])
        self.assertEqual(len(seen), 2)

    def test_later_run_returns_only_unseen_issues(self):
        _, seen = select_new_issues([issue(1)], None, now=self.NOW)
        new, seen = select_new_issues([issue(1), issue(2)], seen, now=self.NOW)
        self.assertEqual([i["number"] for i in new], [2])
        self.assertEqual(len(seen), 2)

    def test_old_entries_that_disappeared_are_pruned(self):
        seen = {"https://old": "2026-01-01T00:00:00Z"}
        _, seen = select_new_issues([issue(1)], seen, now=self.NOW)
        self.assertNotIn("https://old", seen)

    def test_messages_fit_discord_limit(self):
        lines = [f"- line {i} " + "x" * 120 for i in range(100)]
        msgs = chunk_lines("header", lines, DISCORD_LIMIT)
        self.assertGreater(len(msgs), 1)
        self.assertTrue(all(len(m) <= DISCORD_LIMIT for m in msgs))
        self.assertEqual(sum(m.count("- line") for m in msgs), 100)

    def test_failed_webhook_is_logged(self):
        with patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": "https://discord.test/hook"}, clear=True):
            notifier = Notifier()
        resp = MagicMock(status_code=400, text="bad request")
        with patch("tracker.notifier.requests.post", return_value=resp), \
                self.assertLogs("cncf_tracker", level="ERROR") as logs:
            notifier.notify([issue(1)])
        self.assertIn("HTTP 400", logs.output[0])


class TestSearchFixes(unittest.TestCase):
    def test_search_follows_pages_until_short_page(self):
        client = GitHubClient(token="t")
        full = MagicMock(status_code=200, headers={}, text="")
        full.json.return_value = {"items": [{"id": i} for i in range(100)]}
        short = MagicMock(status_code=200, headers={}, text="")
        short.json.return_value = {"items": [{"id": 100}]}
        client.session.get = MagicMock(side_effect=[full, short])
        with patch("tracker.github_client.time.sleep"):
            items = client.search_issues("q")
        self.assertEqual(len(items), 101)
        self.assertEqual(client.session.get.call_args_list[1].kwargs["params"]["page"], 2)

    def test_foundation_query_excludes_claimed_issues(self):
        client = GitHubClient(token="t")
        queries = []
        with patch.object(client, "search_issues", side_effect=lambda q: queries.append(q) or []), \
                patch("tracker.github_client.time.sleep"):
            client.fetch_gsoc_issues(
                [{"repo": "a/b"}], ["good first issue"],
                min_comments=0, max_comments=6,
                require_unassigned=True, require_no_linked_prs=True,
            )
        self.assertIn("no:assignee", queries[0])
        self.assertIn("-linked:pr", queries[0])
        self.assertIn("comments:0..6", queries[0])

    def test_foundation_drops_assigned_issue_from_results(self):
        client = GitHubClient(token="t")
        assigned = {
            "id": 1, "number": 1, "title": "t",
            "html_url": "https://github.com/a/b/issues/1",
            "labels": [{"name": "good first issue"}],
            "assignees": [{"login": "someone"}],
        }
        with patch.object(client, "search_issues", return_value=[assigned]), \
                patch("tracker.github_client.time.sleep"):
            out = client.fetch_cncf_issues([{"repo": "a/b"}], ["good first issue"])
        self.assertEqual(out, [])


class TestHtmlEscaping(unittest.TestCase):
    def test_script_tag_in_title_cannot_break_out(self):
        html = generate_html_page([issue(1, title="</script><img src=x onerror=alert(1)>")])
        data = re.search(
            r'<script id="issues-data" type="application/json">(.*?)</script>', html, re.S
        ).group(1)
        self.assertNotIn("<", data)
        self.assertEqual(json.loads(data)[0]["title"], "</script><img src=x onerror=alert(1)>")


if __name__ == "__main__":
    unittest.main()
