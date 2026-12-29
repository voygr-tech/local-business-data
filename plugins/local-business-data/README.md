# VOYGR: Local Business Data

Data enrichment for your own list of businesses: Local Business Data checks
each one, fills in missing phones, websites, hours and owners, flags
businesses that closed or moved, and shows every change before you export.

The plugin adds the `local-business-data` skill and connects the VOYGR places
MCP server. The server uses your VOYGR account and credit balance. You sign
in once in your browser and do not need an API key. It works only on the
rows you bring; it never searches for new businesses.

## Getting started

Sign in to your VOYGR account in your browser when the plugin's connector
asks. If you have no account, create one at https://app.voygr.tech.

## Try it

> Here is my list of 40 dental offices. Fill in the missing phone numbers,
> websites and opening hours, then show me what changed.

> Check which businesses on my list have closed or moved.

The assistant reads your file, shows how it understood your columns, and asks before
it spends credits. The prices come from VOYGR's server, and it won't start a run
above the price you agreed to.

## Costs

- Uploading a list, reading rows and exporting are free.
- Filling fields and checking businesses cost credits. Each run shows its
  price first and starts only after you agree.
- Only empty cells are filled unless you ask to replace values.
- A completed lookup can be charged even when it finds no answer. Failed
  lookups are free.

## Where the data comes from

Owner and key-people fields return the business contact details of named
people: name, role, business email and business phone. VOYGR collects this
information from publicly available sources, such as business websites,
public business registries and other public web pages. It also comes from
phone calls VOYGR places to the business itself and, where applicable, from
third-party data providers.

VOYGR relies on its legitimate interest in providing business-to-business
prospecting services, and holds only people's professional details.

A business owner or key person can ask VOYGR to stop returning their details
by emailing support@voygr.tech. After verifying the request, VOYGR removes
their contact details and stops returning them through this plugin. The same
address handles requests to see or correct the information. VOYGR cannot
recall copies that customers have already exported. See the
[VOYGR privacy policy](https://voygr.tech/privacy-policy/).

## AI models

When you fill fields, VOYGR sends the place and your field request to
third-party AI models, which write the answers from the sources VOYGR finds.
These models are currently run by Google.

## Hermes

Use Hermes 1.0.0 or later. Once you enable the plugin, run
`hermes mcp login places` and sign in to VOYGR in your browser.

If you use both Local Business Leads and Local Business Data, enable
both before signing in. Run the login command once. You may see a
duplicate server warning because both plugins share one `places` connection.

When you upload a list, you share its rows with VOYGR. Hermes sends
your requests to `api.voygr.tech`. Filling fields and checking businesses
cost VOYGR credits.
Hermes asks for approval even for free calls. Choose **Once** to review
each call, or decline to stop it.

## License

MIT. See [LICENSE.md](LICENSE.md).
