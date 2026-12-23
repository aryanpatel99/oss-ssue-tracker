import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from main import load_nst_orgs, tag_nst_activity  # noqa: E402
from sync_nst_orgs import parse_cards, select_orgs  # noqa: E402
from tracker.github_client import GitHubClient  # noqa: E402


def card(login, contributors=0, programs=(), years=()):
    return {
        "login": login, "name": login.title(), "contributors": contributors,
        "mergedPRs": contributors * 2, "programs": list(programs), "years": list(years),
        "topRepo": {"repo": f"{login}/main", "merged": 1},
    }


class TestSyncNstOrgs(unittest.TestCase):
    def test_parse_cards_from_flight_payload(self):
        payload = json.dumps('x{"cards":[{"login":"apache"}],"counts":{}}y')
        html = f'<script>self.__next_f.push([1,{payload}])</script>'
        self.assertEqual(parse_cards(html), [{"login": "apache"}])

    def test_selection_rules(self):
        cards = [
            card("gsoc-now", 0, ["gsoc"], [2026]),       # current GSoC -> keep
            card("gsoc-old", 0, ["gsoc"], [2019]),       # old GSoC, no NST -> drop
            card("lfx-nst", 1, ["lfx"]),                 # programme + NST -> keep
            card("popular", 3, []),                      # 3 NST outside programmes -> keep
            card("random", 2, []),                       # 2 NST outside programmes -> drop
        ]
        picked = [o["org"] for o in select_orgs(cards, gsoc_year=2026, min_nst_outside=3)]
        self.assertEqual(sorted(picked), ["gsoc-now", "lfx-nst", "popular"])
        self.assertEqual(picked[0], "popular")  # most NST contributors first


class TestLoadNstOrgs(unittest.TestCase):
    def test_excluded_orgs_are_skipped_case_insensitively(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nst_orgs.yaml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("orgs:\n- org: apache\n- org: LingDojo\n")
            self.assertEqual([o["org"] for o in load_nst_orgs(path, ["lingdojo"])], ["apache"])
            self.assertEqual(len(load_nst_orgs(path)), 2)


class TestOrgSearch(unittest.TestCase):
    def test_batches_fit_query_length_limit(self):
        orgs = [f"organisation-{i:03d}" for i in range(60)]
        fixed = "x" * 120
        batches = GitHubClient.batch_orgs_by_length(orgs, fixed)
        self.assertEqual(sum(len(b) for b in batches), 60)
        for b in batches:
            query = " ".join(f"org:{o}" for o in b) + " " + fixed
            self.assertLessEqual(len(query), GitHubClient.MAX_QUERY_LENGTH)

    def test_org_query_has_labels_and_claim_filters(self):
        client = GitHubClient(token="t")
        queries = []
        item = {
            "id": 7, "number": 7, "title": "Fix docs",
            "html_url": "https://github.com/Apache/demo/issues/7",
            "labels": [{"name": "good first issue"}], "comments": 0,
        }
        with patch.object(client, "search_issues", side_effect=lambda q: queries.append(q) or [item]), \
                patch("tracker.github_client.time.sleep"):
            out = client.fetch_org_issues(
                [{"org": "apache", "name": "Apache", "nst_contributors": 43}],
                ["good first issue", "help wanted"], max_comments=6,
            )
        self.assertIn('label:"good first issue","help wanted"', queries[0])
        self.assertIn("org:apache", queries[0])
        self.assertIn("no:assignee", queries[0])
        self.assertIn("-linked:pr", queries[0])
        self.assertEqual(out[0]["source"], "NST")
        self.assertEqual(out[0]["nst_contributors"], 43)

    def test_issues_from_other_sources_get_nst_count(self):
        issues = [{"repo": "Meshery/meshery"}, {"repo": "other/x"}]
        tag_nst_activity(issues, [{"org": "meshery", "nst_contributors": 28}])
        self.assertEqual(issues[0]["nst_contributors"], 28)
        self.assertNotIn("nst_contributors", issues[1])


if __name__ == "__main__":
    unittest.main()
