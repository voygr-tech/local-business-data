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


if __name__ == "__main__":
    unittest.main()
