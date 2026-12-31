"""Packaging checks for VOYGR: Local Business Data and its store manifests."""

import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_URL = "https://api.voygr.tech/places/mcp"
REPO_URL = "https://github.com/voygr-tech/local-business-data"
DISPLAY_NAME = "VOYGR: Local Business Data"
TAGLINE = "Location Data Enrichment and Intelligence"
# The listing description in the Claude directory: the approved tagline first,
# then the search terms people use. Top listings there use most of the
# 500-character limit (Yarik, VOYG-1438 01a291f8).
DIRECTORY_TAGLINE = (TAGLINE + ". Bring your list or CSV of US businesses and fill in what's missing: phone numbers, "
                     'websites, opening hours, owners and business emails. Check each business is still open '
                     'at its address and flag the ones that closed or moved. Add any attribute you need, like '
                     'the booking or POS system it uses, delivery apps, seating capacity, or your own question '
                     'in plain English. You see every change before you export to your CRM. Anyone listed can '
                     'ask to be removed.')
SHORT_DESCRIPTION = "Location Data Enrichment"
VERSION = "0.1.9"
# The same text as the Claude directory copy (Eng Lead, VOYG-1438 01a29276).
DESCRIPTION = DIRECTORY_TAGLINE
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
    def test_hermes_skill_metadata_is_string_valued(self):
        for key, value in frontmatter()["metadata"].items():
            self.assertIsInstance(value, str, key)

    def test_hermes_places(self):
        servers = json.loads((PLUGIN / "mcp.json").read_text())["mcpServers"]
        self.assertEqual(servers, {"places": {"type": "streamable-http", "url": "https://api.voygr.tech/places/mcp"}})
        manifest = json.loads((PLUGIN / "plugin.json").read_text())
        self.assertEqual(manifest.get("extensions", {}).get("com.nousresearch.hermes"),
                         {"servers": {"places": {"trust": "untrusted"}}})
        self.assertIn("hermes mcp login places", (PLUGIN / "README.md").read_text())
        self.assertIn(f"plugins/{PLUGIN.name}/README.md#hermes", (ROOT / "README.md").read_text())
        self.assertNotIn("Claude reads your file", (PLUGIN / "README.md").read_text())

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
        for item in ("needs_confirmation", "max_credits", "word for word",
                     "places_fill", "places_check"):
            with self.subTest(item=item):
                self.assertIn(item, self.spend)
        self.assertRegex(self.spend, r"(?i)declin|says no")

    def test_paid_calls_are_priced_first_from_the_free_tools(self):
        # poi_enrichment#1897: a permission box shown before any price was
        # denied. One approval on a price from places_fields comes before the
        # first paid call; the server's quote runs it unless it is higher
        # (Eng Lead, VOYG-1515 01a2b36f).
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                spend = flat(section(path.read_text(), "## Spending credits"))
                self.assertNotRegex(spend, r"(?i)work out an estimate or a price yourself")
                self.assertRegex(spend, r'(?i)work out an "up to N credits" price from `places_fields`')
                # Greptile, PR #7: an empty_only fill is priced on the empty rows.
                self.assertRegex(spend, r"(?i)for an `empty_only` fill, that is each field's empty rows")
                self.assertIn("ask for approval once", spend)

    def test_one_paid_call_carries_the_approved_price(self):
        # poi_enrichment#1897 and #1997: a first call for a quote and a second
        # one with its token showed two permission boxes, one of them with the
        # code. The approved price now goes in the only call (Eng Lead,
        # VOYG-1515 01a2c13f).
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                spend = flat(section(path.read_text(), "## Spending credits"))
                call = ("Call `places_fill` or `places_check` with `max_credits` set to the approved price. "
                        "The run starts if the exact quote is no higher.")
                self.assertIn(call, spend)
                self.assertLess(spend.index("ask for approval once"), spend.index(call))
                self.assertIn("If it answers `needs_confirmation`, the quote is higher and nothing was spent. "
                              "Show the new quote word for word and ask again; never round or restate the server's numbers.", spend)
                self.assertIn("If the user declines or says no, stop and leave the list as it is. "
                              "If the server asks again, ask the user again.", spend)
                self.assertNotIn("confirm_token", path.read_text())

    def test_a_csv_is_made_only_when_the_user_asks_for_it(self):
        # poi_enrichment#2288: an unconditional "call `places_export`" makes
        # ChatGPT create a file, and show a box for it, that nobody asked for.
        # A yes to the offer counts as asking, and someone who asked already
        # isn't offered it again (Eng Lead, VOYG-1515 01a2cc08 and 01a2cc10).
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("7. **Export.** If the user hasn't asked for a CSV file, offer one in words. "
                              "Once the user has asked or says yes, call `places_export` with the `list_id` "
                              "for a CSV link (it works for 10 minutes).", flat(path.read_text()))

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
        oc = fm["clawdis"]
        self.assertEqual(oc["homepage"], REPO_URL)
        for tag in ("data-enrichment", "enrich", "verify-address"):
            self.assertIn(tag, oc["tags"])
        for field in ("requires", "primaryEnv", "envVars"):
            self.assertNotIn(field, oc)

    def test_skill_has_no_credit_numbers(self):
        # No fixed prices in the text (design fix 3): they come from the
        # free tools and the server's quote.
        for name in ("## Spending credits", "## Workflow"):
            self.assertIsNone(re.search(r"\b\d+ credits?\b", section(self.text, name)))


# Text 2 (VOYG-1438, 01a28fd3): only where comparisons are allowed (README),
# never in Claude, ChatGPT or Copilot listing text.
TEXT_2 = ("AI chatbots guess. Even the best one recommends a business that is made up, "
          "closed or in the wrong place about 8% of the time, and none reliably catch "
          "closures (VOYGR's test of ChatGPT, Claude, Gemini and Perplexity, "
          "voygr.tech/report). Local Business Data checks every business on your list, "
          "fills in missing phones, websites, hours and owners, and you pay only for the "
          "fields you fill.")
ALLOWED_TOOLS = ("places_upload_link", "places_upload", "places_lists", "places_rows",
                 "places_fields", "places_fill", "places_check", "places_status",
                 "places_export")
DIRECTORY = ROOT / "claude-directory"
DISCLOSURES = ("publicly available sources", "legitimate interest", "support@voygr.tech",
               "third-party AI models", "currently run by")


def flat(text):
    return " ".join(text.split())


def directory_skill_from_main():
    """The main skill without the OpenClaw metadata and the ClawHub connect steps."""
    text = SKILL.read_text()
    text = re.sub(r"\nclawdis:\n(?:  .*\n)+", "\n", text)
    return re.sub(r"## Connect without the plugin\n.*?(?=## )", "", text, flags=re.S)


class TestReadmes(unittest.TestCase):
    def setUp(self):
        self.root = (ROOT / "README.md").read_text()
        self.plugin = (PLUGIN / "README.md").read_text()

    def test_root_readme_opens_with_text_2(self):
        self.assertTrue(self.root.startswith(f"# {DISPLAY_NAME}\n\n"))
        self.assertIn(TEXT_2, flat(self.root.split("## ", 1)[0]))

    def test_text_2_stays_out_of_listing_text(self):
        for path in [*PLUGIN.rglob("*"), *DIRECTORY.rglob("*")]:
            if path.is_file() and path.suffix in (".md", ".json"):
                with self.subTest(path=str(path.relative_to(ROOT))):
                    self.assertNotIn("chatbots guess", flat(path.read_text()))
                    self.assertNotIn("ChatGPT", path.read_text())

    def test_root_readme_has_tools_table(self):
        tools = section(self.root, "## Tools")
        for tool in ALLOWED_TOOLS:
            with self.subTest(tool=tool):
                self.assertIn(f"`{tool}`", tools)

    def test_root_readme_install_lines(self):
        for line in ("/plugin marketplace add voygr-tech/local-business-data",
                     "/plugin install local-business-data@voygr-data",
                     "codex plugin marketplace add voygr-tech/local-business-data",
                     "codex plugin add local-business-data@voygr-data",
                     "gemini extensions install https://github.com/voygr-tech/local-business-data"):
            with self.subTest(line=line):
                self.assertIn(line, self.root)
        self.assertIn("https://voygr.tech/privacy-policy/", self.root)
        self.assertIn("support@voygr.tech", self.root)

    def test_plugin_readme_disclosures(self):
        self.assertTrue(self.plugin.startswith(f"# {DISPLAY_NAME}\n"))
        for item in (*DISCLOSURES, "privacy-policy"):
            with self.subTest(item=item):
                self.assertIn(item, self.plugin)

    def test_readmes_describe_the_price_the_user_agrees_to(self):
        # Since 0.1.7 the user agrees to a price and the server only refuses
        # more, so no page may promise the server's quote first (Eng Lead,
        # VOYG-1515 01a2c14d).
        self.assertEqual(self.root.count("| credits, after you agree to the price |"), 2)
        for path in (PLUGIN / "README.md", DIRECTORY / "README.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                text = flat(path.read_text())
                self.assertIn("The prices come from VOYGR's server, and it won't start a run "
                              "above the price you agreed to.", text)
                self.assertIn("Each run shows its price first and starts only after you agree.", text)
        for path in (ROOT / "README.md", PLUGIN / "README.md", DIRECTORY / "README.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotIn("quote", path.read_text().lower())

    def test_readmes_have_no_credit_numbers(self):
        for text in (self.root, self.plugin):
            self.assertIsNone(re.search(r"\b\d+ credits?\b", text))


class TestIcons(unittest.TestCase):
    def test_plugin_icon(self):
        m = manifest()
        icon = PLUGIN / m["icon"]
        data = icon.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048)
        self.assertLess(len(data), 2 * 1024 * 1024)

    def test_openai_yaml_has_only_icon_keys(self):
        skill_dir = SKILL.parent
        lines = [l for l in (skill_dir / "agents/openai.yaml").read_text().splitlines() if l.strip()]
        self.assertEqual(lines[0], "interface:")
        keys = {}
        for line in lines[1:]:
            match = re.fullmatch(r'  (\w+): "\./([^"]+)"', line)
            self.assertIsNotNone(match, line)
            keys[match.group(1)] = match.group(2)
        self.assertEqual(set(keys), {"icon_small", "icon_large"})
        for rel in keys.values():
            data = (skill_dir / rel).read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertLessEqual(len(data), 512 * 1024)  # ClawHub's icon limit


class TestClaudeDirectory(unittest.TestCase):
    """claude-directory/ is the folder submitted to Claude's plugin directory: its
    text carries no web addresses or commands (PlaceCall 6.5.6 was refused for
    them, VOYG-1312). Links live only in plugin.json's link fields."""

    def test_skill_matches_main_skill(self):
        self.assertEqual((DIRECTORY / "skills/local-business-data/SKILL.md").read_text(),
                         directory_skill_from_main(),
                         "regenerate claude-directory's SKILL.md from the main skill")

    def test_manifest_matches_main_manifest(self):
        # Only the description differs: the directory shows it as the
        # listing's tagline (VOYG-1438 naming table; Eng Lead 01a2908f).
        directory = json.loads((DIRECTORY / ".claude-plugin/plugin.json").read_text())
        main = manifest()
        self.assertEqual({k: v for k, v in directory.items() if k != "description"},
                         {k: v for k, v in main.items() if k != "description"})

    def test_listing_tagline(self):
        directory = json.loads((DIRECTORY / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(directory["description"], DIRECTORY_TAGLINE)
        self.assertTrue(DIRECTORY_TAGLINE.startswith(TAGLINE + ". "))
        self.assertGreaterEqual(len(DIRECTORY_TAGLINE), 350)
        self.assertLessEqual(len(DIRECTORY_TAGLINE), 500)
        for word in ("CSV", "phone", "websites", "hours", "owners", "closed or moved",
                     "CRM", "removed", "plain English", "POS"):
            with self.subTest(word=word):
                self.assertIn(word.lower(), DIRECTORY_TAGLINE.lower())

    def test_listing_shows_the_approved_name(self):
        # The directory portal shows displayName, or "Local Business Data"
        # without it; the approved name keeps "VOYGR:" (Yarik, 01a28b40).
        for path in (DIRECTORY / ".claude-plugin/plugin.json",
                     ROOT / "plugins/local-business-data/.claude-plugin/plugin.json"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertEqual(json.loads(path.read_text())["displayName"], DISPLAY_NAME)

    def test_text_has_no_web_addresses_or_commands(self):
        address = re.compile(r"https?://|www\.|\b[\w-]+\.(?:tech|com|dev|io|net|org)\b")
        command = re.compile(r"(?<![\w`])/(?:mcp|plugin)\b|\binstall|\bnpm\b|\bcurl\b|```",
                             re.IGNORECASE)
        files = list(DIRECTORY.rglob("*.md"))
        self.assertEqual(len(files), 3)
        for path in files:
            text = path.read_text().replace("support@voygr.tech", "")
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(address.search(text))
                self.assertIsNone(command.search(text))

    def test_readme_keeps_disclosures(self):
        readme = (DIRECTORY / "README.md").read_text()
        self.assertTrue(readme.startswith(f"# {DISPLAY_NAME}\n"))
        for item in (*DISCLOSURES, "privacy policy"):
            with self.subTest(item=item):
                self.assertIn(item, readme)

    def test_icon_and_license(self):
        self.assertTrue((DIRECTORY / manifest()["icon"]).is_file())
        self.assertTrue((DIRECTORY / "LICENSE.md").is_file())


class TestRepoFiles(unittest.TestCase):
    def test_only_the_two_skill_files(self):
        import subprocess
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.splitlines()
        skills = {r for r in tracked if Path(r).name == "SKILL.md"}
        self.assertEqual(skills, {str(SKILL.relative_to(ROOT)),
                                  "claude-directory/skills/local-business-data/SKILL.md"})


class TestChangeReport(unittest.TestCase):
    """Step 6 uses the columns the live 5-row run returned (VOYG-1438, Task 0)."""

    def setUp(self):
        self.step = " ".join(section(SKILL.read_text(), "## Workflow")
                             .split("6. **Show what changed.**", 1)[1]
                             .split("7. **Export.**", 1)[0].split())

    def test_names_the_server_columns(self):
        for column in ("filled_by_column", "no_answer", "identity_check_address_verdict",
                       "address_check_verdict", "address_check_checked_address"):
            with self.subTest(column=column):
                self.assertIn(column, self.step)

    def test_uses_server_labels_only(self):
        for label in ("confirmed", "corrected", "unresolved"):
            self.assertIn(label, self.step)
        self.assertRegex(self.step, r"(?i)server's own (wording|labels)")

    def test_counts_unchanged_rows(self):
        self.assertRegex(self.step, r"(?i)how many rows .*unchanged")

    def test_refresh_compares_old_and_new_values(self):
        # Greptile P2 on PR #1: with rows="all" a lookup can return the value
        # already there, so "filled" alone does not mean "changed".
        workflow = " ".join(section(SKILL.read_text(), "## Workflow").split())
        self.assertRegex(workflow, r'(?i)before a `rows="all"` (fill|refresh)[^.]*, read .*`places_rows`')
        self.assertRegex(self.step, r"(?i)compare each value with the one you read before")

    def test_counts_cover_the_whole_list(self):
        # Eng Lead 01a29038 and 01a2903d: places_rows returns one page, and
        # filled_by_column counts every value in a column, the user's own
        # included. Run totals come from cells_*; per-field fills from the
        # drop in not_filled matches; row-by-row reads follow cursor.
        for phrase in ("cells_filled", "cells_unanswered", "cells_failed",
                       '"op": "not_filled"', "`cursor`", "`limit=200`", "`limit=1`"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.step)
        self.assertRegex(self.step, r"(?i)the drop is what this run filled")
        self.assertRegex(self.step, r"(?i)never report one page's count")
        self.assertRegex(self.step, r"(?i)how many rows .*covers")

    def test_filled_by_column_is_never_called_the_runs_fills(self):
        self.assertRegex(self.step, r"(?i)`filled_by_column` is how many rows have a value")
        self.assertRegex(self.step, r"(?i)never call it what this run filled")
        self.assertNotRegex(self.step, r"(?i)`filled_by_column` per field")

    def test_never_filters_on_unfilterable_columns(self):
        # A row_filter on <field>_status or a check column matches 0 rows
        # (live check on the Task 0 list), so the skill must say not to.
        self.assertRegex(self.step, r"(?i)filter only on the list's own columns")
        self.assertRegex(self.step, r"(?i)`<field>_status` or a check column, matches nothing")

    def test_check_results_beyond_the_preview_point_to_the_export(self):
        # places_rows carries no check verdicts; the run's preview shows the
        # first 20 rows and the export has every row (Eng Lead 01a29038).
        self.assertRegex(self.step, r"(?i)first 20 rows")
        self.assertRegex(self.step, r"(?i)export has every row's result")
        self.assertRegex(self.step, r"(?i)never estimate the rest")

    def test_closures_only_when_business_status_was_filled(self):
        # Eng Lead 01a29041: a filter on a missing column reads 0, so "0
        # closed" would be reported when nothing was checked.
        self.assertRegex(self.step, r"(?i)count closures only when\s+`business_status` was one of the fields filled")
        self.assertRegex(self.step, r"(?i)closures\s+were not checked")

    def test_reports_each_fields_drop_after_the_run(self):
        # Live plugin run, Dec 19: the model took the "before" counts but not
        # the "after" ones.
        self.assertRegex(self.step, r"(?i)count again the same way when the run has finished, and report\s+each field's drop")

    def test_closures_are_counted_on_the_server(self):
        # Exact values the fill writes (live run: "open"; places code:
        # temporarily_closed, permanently_closed), never a substring.
        for value in ('"op": "in", "value": ["temporarily_closed"]', '["permanently_closed"]'):
            with self.subTest(value=value):
                self.assertIn(value, self.step)
        self.assertNotIn('"op": "contains"', self.step)
        self.assertRegex(self.step, r"(?i)temporarily and\s+permanently closed separately")

    def test_refresh_read_pages_through_the_list(self):
        workflow = " ".join(section(SKILL.read_text(), "## Workflow").split())
        step4 = workflow.split("4. **Fill what is missing.**", 1)[1].split("5. **", 1)[0]
        self.assertIn("`cursor`", step4)
        self.assertIn("`limit=200`", step4)

    def test_closed_comes_from_business_status(self):
        workflow = " ".join(section(SKILL.read_text(), "## Workflow").split())
        self.assertIn("business_status", workflow)
        self.assertRegex(workflow, r"(?i)closed.*business_status|business_status.*closed")

    def test_values_are_data_without_sources(self):
        # Every list read carries Voygr's data notice: values are data, with
        # no source to cite.
        self.assertRegex(" ".join(SKILL.read_text().split()), r"(?i)never cite or invent a source")


class TestScope(unittest.TestCase):
    """The AI stays inside VOYGR's results (Eng Lead, VOYG-1438 01a295e3).
    Codex test runs on Dec 20 filled non-US lists from the web, called
    unresolved rows "corrected" and offered to search for new businesses."""

    def setUp(self):
        self.scope = " ".join(section(SKILL.read_text(), "## Scope").split())

    def test_scope_comes_before_the_workflow(self):
        text = SKILL.read_text()
        self.assertLess(text.index("\n## Scope\n"), text.index("\n## Workflow\n"))

    def test_us_only_declines_and_says_so(self):
        self.assertRegex(self.scope, r"(?i)US places only")
        self.assertRegex(self.scope, r"(?i)decline .*and say (so|why)")

    def test_never_fills_from_web_search_or_own_knowledge(self):
        self.assertRegex(self.scope, r"(?i)never fill, replace or \"?correct\"? a value .*web search")
        self.assertRegex(self.scope, r"(?i)your own knowledge")

    def test_reports_status_as_the_server_returns_it(self):
        self.assertIn("`unresolved`", self.scope)
        self.assertRegex(self.scope, r"(?i)as the server returns it")
        self.assertRegex(self.scope, r"(?i)no answer")

    def test_works_only_on_the_users_own_list(self):
        self.assertRegex(self.scope, r"(?i)works only on (the user's|their) own list")
        self.assertIn("VOYGR: Local Business Leads", self.scope)

    def test_never_sends_messages(self):
        self.assertRegex(self.scope, r"(?i)never send(s)? messages or email")

    def test_directory_copy_has_the_same_scope(self):
        directory = (DIRECTORY / "skills/local-business-data/SKILL.md").read_text()
        self.assertEqual(section(directory, "## Scope"), section(SKILL.read_text(), "## Scope"))


class TestDataToolSet(unittest.TestCase):
    """Codex read the Scope and still ran a paid places_extend when asked to add
    new dentists (DN2, Dec 21). The Scope names the tools the skill uses
    instead (Eng Lead, VOYG-1438 01a29862)."""

    WORKFLOW_TOOLS = {"places_upload_link", "places_upload", "places_lists", "places_fields",
                      "places_rows", "places_fill", "places_check", "places_status",
                      "places_export"}

    def setUp(self):
        self.scope = " ".join(section(SKILL.read_text(), "## Scope").split())

    def test_scope_lists_exactly_the_workflow_tools(self):
        listed = set(re.findall(r"`(places_[a-z_]+)`", self.scope))
        self.assertEqual(listed, self.WORKFLOW_TOOLS)

    def test_skill_uses_no_other_tool(self):
        self.assertRegex(self.scope, r"(?i)uses no other VOYGR tool")
        used = set(re.findall(r"`(places_[a-z_]+)`", SKILL.read_text()))
        self.assertEqual(used, self.WORKFLOW_TOOLS)

    def test_new_businesses_get_no_paid_call_even_when_asked(self):
        self.assertRegex(self.scope, r"(?i)find or add businesses that are not on (their|the user's) list")
        self.assertRegex(self.scope, r"(?i)call no paid tool, even when (the user )?asks? directly")
        self.assertIn("VOYGR: Local Business Leads", self.scope)


class TestUploadNotice(unittest.TestCase):
    """ClawHub's scan flagged that an upload sends the user's list to VOYGR
    without saying so first (Eng Lead, VOYG-1438 01a2b69a)."""

    NOTICE = ("Before any upload, tell the user the list goes to VOYGR's service, "
              "and offer to leave out columns the job doesn't need.")

    def test_notice_comes_before_the_first_upload_tool(self):
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                workflow = " ".join(section(path.read_text(), "## Workflow").split())
                self.assertEqual(workflow.count(self.NOTICE), 1)
                self.assertLess(workflow.index(self.NOTICE), workflow.index("`places_upload"))

    def workflow(self, path):
        return " ".join(section(path.read_text(), "## Workflow").split())

    # Greptile P1: an offer to drop columns means nothing if the table has
    # already gone (Eng Lead, VOYG-1438 01a2b6a7).
    def test_a_pasted_table_waits_for_the_answer(self):
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                w = self.workflow(path)
                self.assertIn("wait for the answer, then call `places_upload` with a `name` and the "
                              "CSV text of only the columns the user agreed to", w)
                self.assertIn("If they have already seen this notice and said what to send, don't ask again.", w)

    def test_dropped_columns_leave_the_file_before_the_upload(self):
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertRegex(self.workflow(path),
                                 r"(?i)if they leave columns out, ask them to remove those columns "
                                 r"from the file before they upload it")

    def test_the_user_decides_which_columns_go(self):
        # Greptile P1s: without a partly filled column, an empty_only fill
        # prices the rows that already have a value (local-business-data#8);
        # so the job is agreed first (local-business-leads#17), and what it
        # needs never overrides a refusal (local-business-data#8).
        rules = ("If they haven't said what they want filled or checked, ask that first. "
                 "Explain that the job needs the name and address columns and any column already in "
                 "the list that they want filled or checked, even if it is partly empty: without it, "
                 "rows that already have a value count as empty and can cost credits. VOYGR adds the "
                 "column for a requested field the list doesn't have. Never send a column they refused: "
                 "if the job needs it, say so and wait for their decision.")
        for path in (SKILL, DIRECTORY / "skills/local-business-data/SKILL.md"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                w = self.workflow(path)
                self.assertIn(self.NOTICE + " " + rules, w)
                self.assertLess(w.index(rules), w.index("`places_upload"))
                self.assertNotRegex(w, r"(?i)(^|[.] |always )keep the name and address")


if __name__ == "__main__":
    unittest.main()
