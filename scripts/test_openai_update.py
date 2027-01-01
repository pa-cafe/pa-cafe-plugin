import copy
import unittest

from openai_update import MANIFEST, MCP, ROOT, classify, package, summary

STAGE = "Stage Update 與重連"
REVIEW = "Plugin ZIP 新版送審"
MANUAL = "人工確認"
SCAN = "MCP 重掃"


class UpdateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = package(ROOT)

    def setUp(self):
        self.next = copy.deepcopy(self.before)
        self.server = self.next[MCP]["mcpServers"]["pa-cafe"]
        self.auth = self.server["extensions"]["com.openai"]["auth"]

    def compare(self):
        return classify(self.before, self.next)

    def test_unchanged_package_and_unconfirmed_directory(self):
        self.assertEqual(self.compare(), {})
        self.assertNotIn(MANUAL, summary(self.before, self.next, "openai-v0.2.0"))
        self.assertIn(MANUAL, summary(self.before, self.next, "v0.2.0"))

    def test_unknown_baseline(self):
        self.assertIn(MANUAL, classify(None, self.next))
        with self.assertRaises(ValueError):
            summary(self.before, self.next, "v0.2.0\n## bad")

    def test_skills_icons_manifest_and_removed_entries(self):
        for path in ["skills/pa-cafe/SKILL.md", "assets/pa-cafe.png", "skills/pa-cafe-chatgpt/SKILL.md"]:
            with self.subTest(path=path):
                content = self.next.pop(path)
                self.assertIn(path, self.compare()[REVIEW][0])
                self.next[path] = content
        self.next[MANIFEST]["interface"]["displayName"] = "Example"
        self.assertEqual(set(self.compare()), {REVIEW})
        self.assertIn("版本未增加", str(self.compare()))

    def test_only_endpoint_and_required_version_increment(self):
        self.server["url"] = "https://example.com/mcp"
        self.next[MANIFEST]["version"] = "1.0.0"
        self.assertEqual(set(self.compare()), {STAGE, SCAN})

    def test_endpoint_change_with_version_rollback_requires_review(self):
        self.server["url"] = "https://example.com/mcp"
        self.next[MANIFEST]["version"] = "0.0.1"
        result = self.compare()
        self.assertEqual(set(result), {REVIEW, STAGE, SCAN})
        self.assertIn("版本未增加", str(result[REVIEW]))

    def test_oauth_and_package_can_be_pending_together(self):
        self.next["skills/pa-cafe-chatgpt/SKILL.md"] += b"\n"
        self.auth["client"]["clientId"] = "test-client-value"
        self.auth["baseScopes"] = ["test-scope-value"]
        result = self.compare()
        self.assertEqual(set(result), {REVIEW, STAGE, SCAN})
        self.assertIn("auth.client", str(result))
        self.assertIn("auth.baseScopes", str(result))
        self.assertNotIn("test-client-value", str(result))
        self.assertNotIn("test-scope-value", str(result))

    def test_reordered_fields_are_not_a_change(self):
        self.server["extensions"]["com.openai"]["auth"] = dict(reversed(self.auth.items()))
        self.assertEqual(self.compare(), {})

    def test_unsupported_downgrade(self):
        self.auth["type"] = "none"
        self.assertEqual(set(self.compare()), {MANUAL})

    def test_server_key_change(self):
        self.next[MCP]["mcpServers"] = {"other": self.server}
        self.assertIn(MANUAL, self.compare())


if __name__ == "__main__":
    unittest.main()
