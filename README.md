# New Trucking Companies — MCP Server

A trucking company is most reachable the week it files: it needs
authority, insurance, a factoring relationship, dispatch, an ELD,
fuel, and drivers — and it has chosen none of them yet. This MCP
server hands an AI assistant every newly filed trucking company
in nine states, straight from Secretary of State filings, so the
people who sell to carriers can work the list while it is fresh.

Built for insurance agents writing new ventures, factoring
companies, dispatch services, ELD and compliance vendors, and
anyone whose territory is new carriers.

**The trucking slice of 5,827,957 filings · 9 states · refreshed
from the state sources** (dataset generated 2026-11-26).

## Tools

| Tool | What it does |
|---|---|
| `new_trucking_companies(state, days, limit)` | The newest trucking filings in one state, or all nine — name, filing date, city and county, entity type, and charter number for every carrier. |
| `trucking_companies_hiring_cdl(state, days, limit)` | The same slice narrowed to the `likely-hiring-cdl-drivers` segment: new carriers likely to be putting drivers in seats. The first call list for recruiting, insurance, and factoring. |
| `trucking_count_by_state(days)` | New trucking filings per covered state in the window — aim a territory before pulling lists. States whose count call fails are reported, never silently zeroed. |

The underlying filings dataset covers PA (2,386,129 filings),
CT (1,310,099), NY (750,671), CO (536,338), IA (351,617),
OR (203,815), LA (126,710), AK (103,655), and FL (58,923). The
trucking tools filter that dataset live to its
`trucking-and-transport` industry category; the counts you get
back are the live counts for the slice, returned by the API on
every call.

## Run it

```bash
pip install -r requirements.txt
export FILINGS_API_KEY=<your filings API key>
python3 mcp_server.py                    # stdio (default)
python3 mcp_server.py --transport streamable-http --port 8796
```

The server is a thin wrapper over the hosted New Business
Filings API (`https://la-new-business-filings-api.onrender.com`,
overridable with `FILINGS_API_BASE`). It holds no data and no
keys of its own: bring your own filings API key — the
`FILINGS_API_KEY` environment variable for stdio, or the
`X-API-Key` header for the HTTP transport. Every tool call is an
API call under your key, with the API's scope and daily quota
applied exactly as for a direct REST call (`trucking_count_by_state`
makes nine lightweight calls, one per state). The HTTP transport
also answers `GET /health`. Tests:
`python3 -m unittest discover -s tests -v`.

## Honest limits

- **Trucking is inferred from the business name** by the API's
  classifier. "XYZ Logistics LLC" is in the slice; a carrier
  filed under a name that says nothing about trucking is not,
  and no filter can find it here. The slice is a strong working
  list, not the complete registry of new carriers.
- **The CDL segment is a likely-need inference** from the
  filing — a reason to call first, not a verified job posting
  and not a promise the carrier is hiring.
- **`days` is anchored to the dataset, not to today.** It counts
  back from the newest filing in the data (per state, when one
  state is in play), and the dataset is refreshed from the state
  sources on a cycle — a current list, not a real-time filing
  wire.
- **Filings are formations, not operating authority.** A new
  filing says a company was created; it does not by itself prove
  a USDOT number, an MC authority, or a truck on the road.

## License

MIT — see `LICENSE`. The filings data is compiled from public
Secretary of State records served by the New Business Filings
API.


## Pricing (Ladder B)

Pricing (Ladder B): Free tier 50 requests per day. City Heavy $129 per month, 5,000 requests per month included, overage $0.025 per request. Full State Heavy $349 per month, 20,000 requests per month included, overage $0.020 per request. National Pro $899 per month, 60,000 requests per month included, overage $0.012 per request. Enterprise from $12,000 per year, sold directly, with custom volume, bulk delivery, multi key, and invoice billing. Annual billing costs ten months. Founding subscribers from the first year keep their locked rate for life while their plan stays active; these prices apply to new buyers and new keys only.
