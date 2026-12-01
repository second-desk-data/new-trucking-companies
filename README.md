# New Trucking Companies

Every newly filed trucking company in nine states, straight from Secretary of State filings, while the list is still fresh.

A trucking company is most reachable the week it files. It needs authority, insurance, a factoring relationship, dispatch, an ELD, fuel, and drivers, and it has chosen none of them yet. This server hands an AI assistant the trucking slice of the filings dataset: 5,827,957 filings across AK, CO, CT, FL, IA, LA, NY, OR, PA, filtered live to the trucking and transport industry category. It is a thin wrapper over the hosted New Business Filings API and holds no data of its own. Built for insurance agents writing new ventures, factoring companies, dispatch services, ELD and compliance vendors, and anyone whose territory is new carriers.

## Tools

| Tool | What it returns |
|---|---|
| `new_trucking_companies` | The newest trucking filings in one state, or all nine: name, filing date, city and county, entity type, and charter number for every carrier. |
| `trucking_companies_hiring_cdl` | The same slice narrowed to the likely hiring CDL drivers segment: new carriers likely to be putting drivers in seats. |
| `trucking_count_by_state` | New trucking filings per covered state in the window, so a territory can be aimed before lists are pulled. States whose count call fails are reported, never silently zeroed. |

## Setup

1. Clone this repo.
2. Install the one dependency, the MCP SDK: `pip install -r requirements.txt`
3. Set your filings API key: `export FILINGS_API_KEY=<your filings API key>`. A free key covers all states at 50 searches a day and is self serve from the API site. Without a key the server still boots and lists its tools; tool calls report the missing key instead of failing to start.
4. Run it: `python3 mcp_server.py` for stdio, or `python3 mcp_server.py --transport streamable-http --port 8796` for HTTP, where the key travels in the `X-API-Key` header. The HTTP transport also answers `GET /health`. `FILINGS_API_BASE` overrides the API address if you run your own filings API.

Run the tests with `python3 -m unittest discover -s tests -v`. Note that `trucking_count_by_state` makes nine light API calls under your key, one per state.

## Example

Request, `trucking_count_by_state` with `{"days": 30}`. The response gives the count of new trucking filings for each of the nine states over the last 30 days of the dataset. Aim the territory with that, then pull the carriers themselves with `new_trucking_companies` for the state that earned it.

## Limits

- Trucking is inferred from the business name by the API classifier. A carrier filed under a name that says nothing about trucking is not in the slice, and no filter can find it here. The slice is a strong working list, not the complete registry of new carriers.
- The CDL segment is a likely need inference from the filing: a reason to call first, not a verified job posting and not a promise the carrier is hiring.
- `days` is anchored to the dataset, not to today. It counts back from the newest filing in the data, and the dataset is refreshed from the state sources on a cycle.
- A filing is a formation, not operating authority. It does not by itself prove a USDOT number, an MC authority, or a truck on the road.
- Your key's scope and daily quota apply exactly as they do for a direct API call.

## Pricing (Ladder B)

Pricing (Ladder B): Free tier 50 requests per day. City Heavy $129 per month, 5,000 requests per month included, overage $0.025 per request. Full State Heavy $349 per month, 20,000 requests per month included, overage $0.020 per request. National Pro $899 per month, 60,000 requests per month included, overage $0.012 per request. Enterprise from $12,000 per year, sold directly, with custom volume, bulk delivery, multi key, and invoice billing. Annual billing costs ten months. Founding subscribers from the first year keep their locked rate for life while their plan stays active; these prices apply to new buyers and new keys only.

## License

MIT. See LICENSE. The filings data is compiled from public Secretary of State records served by the New Business Filings API.
