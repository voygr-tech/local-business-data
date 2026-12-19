"""Packaging checks for VOYGR: Local Business Data and its store manifests."""

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_URL = "https://api.voygr.tech/places/mcp"
REPO_URL = "https://github.com/voygr-tech/local-business-data"
DISPLAY_NAME = "VOYGR: Local Business Data"
SHORT_DESCRIPTION = "Location Data Enrichment"
VERSION = "0.1.0"
# Text 1 from VOYG-1438 comment 01a28fd3, opened with the study's search phrase
# "data enrichment" (no VOYGR listing ranked for any enrichment phrase).
DESCRIPTION = ("Data enrichment for your own list of businesses: Local Business Data "
               "checks each one, fills in missing phones, websites, hours and owners, "
               "flags businesses that closed or moved, and shows every change before "
               "you export.")
KEYWORDS = ["data-enrichment", "enrich", "business-data", "fill-missing-fields",
            "verify-address", "csv", "owner-email", "phone-numbers", "opening-hours",
            "crm-enrichment", "local-business"]
PLUGIN = ROOT / "plugins/local-business-data"
SKILL = PLUGIN / "skills/local-business-data/SKILL.md"
AGENT_PLUGINS = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
AGENT_PLUGINS_MCP = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"


def load(path):
    return json.loads((ROOT / path).read_text())


def manifest():
    return load("plugins/local-business-data/.claude-plugin/plugin.json")


def section(text, heading):
    """Return the body of a `## ` section, up to the next `## ` heading."""
    text = text.replace("\r\n", "\n")
    assert heading + "\n" in text, f"missing section {heading!r}"
    body = text.split(heading + "\n", 1)[1]
    match = re.search(r"^## ", body, re.MULTILINE)
    return body[:match.start()] if match else body


MANIFESTS = {
    "plugins/local-business-data/.claude-plugin/plugin.json": lambda d: d,
    "plugins/local-business-data/.codex-plugin/plugin.json": lambda d: d,
    "plugins/local-business-data/plugin.json": lambda d: d,
    ".cursor-plugin/plugin.json": lambda d: d,
    ".claude-plugin/marketplace.json": lambda d: d["plugins"][0],
}


class TestManifests(unittest.TestCase):
    def test_claude_manifest(self):
        m = manifest()
        self.assertEqual(m["name"], "local-business-data")
        self.assertEqual(m["homepage"], REPO_URL)
        self.assertEqual(m["repository"], REPO_URL)
        self.assertEqual(m["author"], {"name": "VOYGR", "url": "https://voygr.tech"})
        self.assertEqual(m["license"], "MIT")
        self.assertEqual(m["privacyPolicyUrl"], "https://voygr.tech/privacy-policy/")
        self.assertEqual(m["skills"], ["./skills/local-business-data"])
        self.assertEqual(m["mcpServers"], {"places": {"type": "http", "url": MCP_URL}})

    def test_description_version_keywords_match_everywhere(self):
        for path, get in MANIFESTS.items():
            data = get(load(path))
            with self.subTest(path=path):
                self.assertEqual(data["description"], DESCRIPTION)
                self.assertEqual(data["version"], VERSION)
                self.assertEqual(data["keywords"], KEYWORDS)
        g = load("gemini-extension.json")
        self.assertEqual((g["description"], g["version"]), (DESCRIPTION, VERSION))

    def test_keywords_are_kebab_case_and_unique(self):
        self.assertEqual(len(KEYWORDS), len(set(KEYWORDS)))
        for word in KEYWORDS:
            self.assertRegex(word, r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_description_has_no_numbers_or_addresses(self):
        # No credit numbers in copy (design revision 2, fix 3); no addresses in
        # text Claude's policy check reads.
        self.assertIsNone(re.search(r"\d", DESCRIPTION))
        self.assertIsNone(re.search(r"https?://|www\.|\.tech\b", DESCRIPTION))

    def test_marketplace_name_differs_from_leads(self):
        # Leads' marketplace is "voygr"; Claude Code needs distinct names to
        # install both side by side.
        m = load(".claude-plugin/marketplace.json")
        self.assertEqual(m["name"], "voygr-data")
        p = m["plugins"][0]
        self.assertEqual(p["displayName"], DISPLAY_NAME)
        self.assertEqual(p["source"], "./plugins/local-business-data")

    def test_codex_interface(self):
        c = load("plugins/local-business-data/.codex-plugin/plugin.json")
        i = c["interface"]
        self.assertEqual(i["displayName"], DISPLAY_NAME)
        self.assertEqual(i["shortDescription"], SHORT_DESCRIPTION)
        self.assertLessEqual(len(i["shortDescription"]), 30)
        self.assertEqual(i["longDescription"], DESCRIPTION)
        self.assertEqual(i["developerName"], "VOYGR")
        self.assertEqual(i["privacyPolicyURL"], "https://voygr.tech/privacy-policy/")
        self.assertTrue(1 <= len(i["defaultPrompt"]) <= 3)
        for prompt in i["defaultPrompt"]:
            self.assertLessEqual(len(prompt), 512)
            self.assertIsNone(re.search(r"\b(find|search) .* in [A-Z]", prompt),
                              "prompts enrich the user's list; they never search")
        self.assertEqual(c["skills"], "./skills/")
        self.assertEqual(c["mcpServers"], {"places": {"type": "http", "url": MCP_URL}})

    def test_agent_plugins_manifest_is_closed(self):
        m = load("plugins/local-business-data/plugin.json")
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(m), allowed)
        self.assertEqual(m["$schema"], AGENT_PLUGINS)

    def test_agent_plugins_mcp_json(self):
        self.assertEqual(load("plugins/local-business-data/mcp.json"),
                         {"$schema": AGENT_PLUGINS_MCP,
                          "mcpServers": {"places": {"type": "streamable-http", "url": MCP_URL}}})

    def test_gemini_extension(self):
        g = load("gemini-extension.json")
        self.assertEqual(g["name"], "local-business-data")
        # Gemini CLI picks Streamable HTTP from httpUrl; url alone means SSE.
        self.assertEqual(g["mcpServers"], {"places": {"httpUrl": MCP_URL}})
        self.assertNotIn("settings", g)
        self.assertEqual(g["contextFileName"],
                         "plugins/local-business-data/skills/local-business-data/SKILL.md")

    def test_cursor_plugin(self):
        cursor_fields = {
            "name", "displayName", "description", "version", "minClientVersions",
            "author", "publisher", "homepage", "repository", "license", "logo",
            "keywords", "category", "tags", "commands", "agents", "skills",
            "rules", "hooks", "variables", "mcpServers",
        }
        c = load(".cursor-plugin/plugin.json")
        self.assertLessEqual(set(c), cursor_fields)
        self.assertLessEqual(set(c["author"]), {"name", "email"})
        self.assertEqual(c["displayName"], DISPLAY_NAME)
        self.assertEqual(c["skills"], ["./plugins/local-business-data/skills/local-business-data"])
        self.assertEqual(c["mcpServers"], {"places": {"type": "http", "url": MCP_URL}})

    def test_no_api_key_anywhere(self):
        pattern = re.compile(r"VOYGR_API_KEY|X-API-Key|\bapi[_ ]key\b\s*[:=]", re.IGNORECASE)
        for path in ROOT.rglob("*.json"):
            if ".git" in path.parts:
                continue
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(pattern.search(path.read_text()))


FORBIDDEN_TOOLS = ("places_find", "places_areas", "places_categories", "places_count",
                   "places_extend", "places_push")


def frontmatter():
    import yaml
    return yaml.safe_load(SKILL.read_text().split("\n---\n", 1)[0].removeprefix("---\n"))


class TestWorkflow(unittest.TestCase):
    """The skill's behaviour, from design revision 2 (VOYG-1438, 01a28bf0)."""

    def setUp(self):
        self.text = SKILL.read_text()
        self.workflow = section(self.text, "## Workflow")
        self.spend = section(self.text, "## Spending credits")

    def test_skill_never_names_search_or_import_tools(self):
        for tool in FORBIDDEN_TOOLS:
            with self.subTest(tool=tool):
                self.assertNotIn(tool, self.text)

    def test_workflow_uses_the_list_tools(self):
        for tool in ("places_upload_link", "places_upload", "places_lists", "places_rows",
                     "places_fields", "places_fill", "places_check", "places_status",
                     "places_export"):
            with self.subTest(tool=tool):
                self.assertIn(tool, self.workflow)

    def test_fill_uses_empty_only_by_default(self):
        self.assertIn('rows="empty_only"', self.workflow)
        flat = " ".join(self.text.split())
        sentences = [s for s in re.split(r"(?<=[.;])\s", flat) if 'rows="all"' in s]
        self.assertTrue(sentences)
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                self.assertRegex(sentence, r"replac")

    def test_check_never_uses_empty_only(self):
        step = self.workflow.split("places_check", 1)[1]
        self.assertIn("identity", step)
        self.assertNotIn('places_check` with `rows="empty_only"', self.workflow)

    def test_paid_calls_confirm_with_server_quote(self):
        for item in ("needs_confirmation", "confirm_token", "word for word",
                     "places_fill", "places_check"):
            with self.subTest(item=item):
                self.assertIn(item, self.spend)
        self.assertRegex(self.spend, r"(?i)declin|says no")
        self.assertRegex(self.spend, r"(?i)never .*(estimate|quote) .*yourself|never work out")

    def test_column_mapping_before_paid_calls(self):
        self.assertLess(self.workflow.index("upload_report"), self.workflow.index("places_fill"))
        self.assertRegex(self.workflow[:self.workflow.index("places_fill")], r"(?i)confirm")

    def test_refresh_everything_is_said_back(self):
        # Review Focus 2: replacing values only on an explicit ask, said back first.
        self.assertRegex(" ".join(self.workflow.split()), r"(?i)replace.*say that it will replace")

    def test_no_api_key(self):
        self.assertIsNone(re.search(r"VOYGR_API_KEY|X-API-Key|\$[A-Z_]{3,}", self.text))
        self.assertRegex(section(self.text, "## Sign in"), r"(?i)do not ask .*api key")

    def test_connect_without_plugin(self):
        body = section(self.text, "## Connect without the plugin")
        for item in (MCP_URL, "Streamable HTTP", "places", "OpenClaw", "browser"):
            with self.subTest(item=item):
                self.assertIn(item, body)

    def test_frontmatter(self):
        fm = frontmatter()
        self.assertEqual(fm["name"], "local-business-data")
        self.assertTrue(fm["description"].startswith("Enrich your own list of businesses"))
        self.assertIn("data enrichment", fm["description"])
        self.assertIn("Use when", fm["description"])
        self.assertLessEqual(len(fm["description"]), 1024)
        self.assertEqual(fm["metadata"]["version"], VERSION)
        oc = fm["metadata"]["openclaw"]
        self.assertEqual(oc["homepage"], REPO_URL)
        for tag in ("data-enrichment", "enrich", "verify-address"):
            self.assertIn(tag, oc["tags"])
        for field in ("requires", "primaryEnv", "envVars"):
            self.assertNotIn(field, oc)

    def test_skill_has_no_credit_numbers(self):
        # Prices come only from the server's quote (design fix 3).
        for name in ("## Spending credits", "## Workflow"):
            self.assertIsNone(re.search(r"\b\d+ credits?\b", section(self.text, name)))


if __name__ == "__main__":
    unittest.main()
