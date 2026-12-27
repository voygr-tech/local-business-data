# VOYGR: Local Business Data

AI chatbots guess. Even the best one recommends a business that is made up,
closed or in the wrong place about 8% of the time, and none reliably catch
closures (VOYGR's test of ChatGPT, Claude, Gemini and Perplexity,
voygr.tech/report). Local Business Data checks every business on your list,
fills in missing phones, websites, hours and owners, and you pay only for the
fields you fill.

A plugin for Claude Code, Codex, GitHub Copilot, Gemini CLI, Cursor and
OpenClaw. Bring a CSV of US businesses (a CRM export, a lead sheet, a store
list); it fills the empty cells, checks each business is still at its
address, shows what changed, and exports the enriched list. It runs on the
VOYGR places MCP server (`https://api.voygr.tech/places/mcp`) and signs you in
to your VOYGR account in the browser. No API key is needed.

Looking for new businesses instead of enriching your own list? Use
[VOYGR: Local Business Leads](https://github.com/voygr-tech/local-business-leads).

## Install in Claude Code

```
/plugin marketplace add voygr-tech/local-business-data
/plugin install local-business-data@voygr-data
```

On first use, sign in to your VOYGR account when the `places` connector asks.
If you have no account, create one at https://app.voygr.tech.

## Install in Codex

```
codex plugin marketplace add voygr-tech/local-business-data
codex plugin add local-business-data@voygr-data
codex mcp login places
```

The last command opens the browser sign-in.

## Install in Gemini CLI

```
gemini extensions install https://github.com/voygr-tech/local-business-data
```

## Other clients

Hermes 1.0.0 or later: `hermes plugins install voygr-tech/local-business-data/plugins/local-business-data --enable`, then [sign in to VOYGR](plugins/local-business-data/README.md#hermes).

- **GitHub Copilot (CLI and VS Code):** `plugins/local-business-data/` is also an
  Agent Plugins package (`plugin.json`, `mcp.json`, `skills/`). In Copilot CLI:
  `copilot plugin install voygr-tech/local-business-data:plugins/local-business-data`.
- **Cursor:** `.cursor-plugin/plugin.json` at the repository root.
- **OpenClaw (ClawHub skill):** the skill alone carries no server. Add
  `https://api.voygr.tech/places/mcp` in Settings, then MCP, with OAuth sign-in.
- **Any other MCP client:** add `https://api.voygr.tech/places/mcp` as a remote
  (Streamable HTTP) server and sign in when asked.

## Try it

- "Here is my list of 40 dental offices. Fill in the missing phone numbers,
  websites and opening hours, then show me what changed."
- "Check which businesses on my list have closed or moved."
- "Add owner names and emails to my restaurant list and export it as CSV."

## Tools

The skill uses only list tools. It never searches for new businesses.

| Step | Tool | Cost |
|---|---|---|
| Load your list | `places_upload` (pasted table) or `places_upload_link` (file), then `places_lists` | free |
| Check how your columns were read | `places_rows` | free |
| Choose the fields | `places_fields` | free |
| Fill empty cells | `places_fill` with `rows="empty_only"` | credits, after you agree to the server's quote |
| Check each business | `places_check` | credits, after you agree to the server's quote |
| Follow a run, show what changed | `places_status`, `places_rows` | free |
| Export | `places_export` | free |

## Privacy and support

- Privacy policy: https://voygr.tech/privacy-policy/
- Support: support@voygr.tech

## What's here

- `plugins/local-business-data/`: the plugin for Claude Code, Codex and GitHub
  Copilot. `.codex-plugin/plugin.json` there is the Codex listing.
- `claude-directory/`: the copy submitted to Claude's plugin directory. Its
  text has no web addresses or commands; tests keep it in sync with the main
  plugin. Submissions track a `directory-<version>` tag, not `main`.
- `gemini-extension.json`, `.cursor-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`: the other clients' manifests.
- `tests/`: packaging tests.

## Develop

```
python3 -m unittest discover -s tests -v
claude plugin validate --profile directory --strict plugins/local-business-data
claude plugin validate --profile directory --strict claude-directory
claude plugin validate .
```
