#!/usr/bin/env python3
"""
New Trucking Companies — MCP server (Model Context Protocol).

Every newly filed trucking company in nine states, for the people
who sell to carriers at the moment they start: insurance agents,
factoring companies, dispatch services, ELD and compliance
vendors, fuel-card and equipment sellers. Backed by the Second
Desk New Business Filings API (5,827,957 filings across AK, CO,
CT, FL, IA, LA, NY, OR, PA; data generated 2026-11-26), filtered
to the API's trucking-and-transport industry category:

    new_trucking_companies        — newest trucking filings in a
                                    state (or all nine)
    trucking_companies_hiring_cdl — the same slice narrowed to
                                    the likely-hiring-cdl-drivers
                                    need segment: new carriers
                                    likely to be hiring drivers
    trucking_count_by_state       — how many new trucking filings
                                    each covered state produced in
                                    a window, to aim a territory

This server is a thin, honest wrapper: it holds no data and no
keys of its own. Every tool call is a call to the live filings
API (GET /v1/businesses) with the caller's own API key, and the
API's scope and daily-quota rules apply exactly as they do to a
direct REST call. Two honesty rules carry through every answer:
the trucking category is inferred from the business name by the
API's classifier (a carrier whose name says nothing about
trucking is not in the slice), and the CDL segment is a
likely-need inference from the filing — a reason to call, never
a verified hiring fact.

API key — supply your own filings API key:
    * stdio transport: set the FILINGS_API_KEY environment variable.
    * streamable-http transport: send the key in the X-API-Key
      header of the MCP HTTP requests (read per-request);
      FILINGS_API_KEY is the fallback when no header is present.
The API base URL defaults to the hosted service and can be
overridden with FILINGS_API_BASE.

age_days semantics are the API's: filed within the last N days of
the dataset's newest filing (per-state anchor when one state is in
play) — the dataset is refreshed from the state sources, it is
not a real-time feed.

Requirements: the official Python MCP SDK:

    pip install -r requirements.txt        # pins mcp>=1.2,<2

Run:
    python3 mcp_server.py                          # stdio (default)
    python3 mcp_server.py --transport streamable-http --port 8796
The streamable-http transport also serves a plain GET /health for
host health checks alongside the MCP endpoint at /mcp.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional

from mcp.server.fastmcp import Context, FastMCP

API_BASE = os.environ.get(
    "FILINGS_API_BASE",
    "https://la-new-business-filings-api.onrender.com").rstrip("/")
STATES = ["AK", "CO", "CT", "FL", "IA", "LA", "NY", "OR", "PA"]
DATASET_RECORDS = 5827957
DATASET_GENERATED_AT = "2026-11-26"
TRUCKING_CATEGORY = "trucking-and-transport"
CDL_NEED = "likely-hiring-cdl-drivers"

mcp = FastMCP(
    "New Trucking Companies",
    instructions=(
        "Newly filed trucking companies in nine states (AK, CO, "
        "CT, FL, IA, LA, NY, OR, PA) from Secretary of State "
        "filings — for insurance, factoring, dispatch, ELD and "
        "other sellers to new carriers. Every call uses the "
        "caller's own filings API key and counts against its daily "
        "quota, exactly like the REST API. The trucking category "
        "is inferred from the business name, and the CDL segment "
        "is a likely-need inference — neither is a verified fact "
        "about the company."),
)


# ---------------------------------------------------------------------------
# Auth: the caller's own key, same rule as the filings MCP server
# ---------------------------------------------------------------------------


def _caller_key(ctx):
    """X-API-Key header (HTTP transport) or FILINGS_API_KEY env (stdio)."""
    if ctx is not None:
        try:
            request = ctx.request_context.request
            if request is not None:
                key = request.headers.get("X-API-Key")
                if key:
                    return key
        except Exception:
            pass  # stdio transport has no HTTP request — env fallback
    return os.environ.get("FILINGS_API_KEY")


def _require_key(ctx):
    key = _caller_key(ctx)
    if not key:
        return None, {
            "error": "missing_api_key",
            "detail": "Supply your own filings API key: the "
                      "FILINGS_API_KEY environment variable (stdio) "
                      "or the X-API-Key header (streamable-http).",
        }
    return key, None


# ---------------------------------------------------------------------------
# API client (stdlib only). One seam: tests stub _api_get.
# ---------------------------------------------------------------------------


def _api_get(path, params, key):
    qs = urllib.parse.urlencode(
        {k: v for k, v in params.items() if v is not None})
    req = urllib.request.Request(
        f"{API_BASE}{path}?{qs}" if qs else f"{API_BASE}{path}",
        headers={"X-API-Key": key, "Accept": "application/json",
                 "User-Agent": "new-trucking-companies-mcp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return json.loads(exc.read().decode("utf-8"))
        except Exception:
            return {"error": f"http_{exc.code}",
                    "detail": "The filings API returned an error "
                              "with no readable body."}
    except Exception as exc:  # network down, DNS, timeout
        return {"error": "api_unreachable",
                "detail": f"The filings API did not answer: {exc}"}


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _check_state(state):
    if state is None:
        return None, None
    s = str(state).strip().upper()
    if s not in STATES:
        return None, {"error": "bad_state",
                      "detail": f"State '{state}' is not covered.",
                      "valid_states": STATES}
    return s, None


def _check_days(days):
    if int(days) < 1:
        return None, {"error": "bad_days",
                      "detail": "days must be a positive integer."}
    return int(days), None


def _clamp_limit(limit):
    return min(max(int(limit), 1), 100)


# ---------------------------------------------------------------------------
# Tool implementations (plain functions; the MCP tools wrap these)
# ---------------------------------------------------------------------------


def new_trucking_companies_impl(key, state=None, days=90, limit=25,
                                fetch=None):
    fetch = fetch or _api_get
    s, err = _check_state(state)
    if err:
        return err
    d, err = _check_days(days)
    if err:
        return err
    return fetch("/v1/businesses",
                 {"state": s, "category": TRUCKING_CATEGORY,
                  "age_days": d, "limit": _clamp_limit(limit)}, key)


def trucking_companies_hiring_cdl_impl(key, state=None, days=90,
                                       limit=25, fetch=None):
    fetch = fetch or _api_get
    s, err = _check_state(state)
    if err:
        return err
    d, err = _check_days(days)
    if err:
        return err
    return fetch("/v1/businesses",
                 {"state": s, "category": TRUCKING_CATEGORY,
                  "need": CDL_NEED, "age_days": d,
                  "limit": _clamp_limit(limit)}, key)


def trucking_count_by_state_impl(key, days=90, fetch=None):
    fetch = fetch or _api_get
    d, err = _check_days(days)
    if err:
        return err
    counts, errors = {}, {}
    for s in STATES:
        body = fetch("/v1/businesses",
                     {"state": s, "category": TRUCKING_CATEGORY,
                      "age_days": d, "limit": 1}, key)
        if "error" in body:
            errors[s] = body["error"]
        else:
            counts[s] = body.get("count", 0)
    out = {"days": d, "category": TRUCKING_CATEGORY,
           "counts_by_state": counts,
           "total": sum(counts.values())}
    if errors:
        out["errors"] = errors
        out["total_note"] = ("Total covers only the states that "
                             "answered; see errors.")
    return out


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def new_trucking_companies(
    ctx: Context,
    state: Optional[str] = None,
    days: int = 90,
    limit: int = 25,
) -> dict:
    """The newest trucking company filings — brand-new carriers,
    the moment they exist. Optional state (one of AK, CO, CT, FL,
    IA, LA, NY, OR, PA) narrows to one state; omit it for all
    nine. days means filed within the last N days of the
    dataset's newest filing (per-state anchor when one state is
    in play). The category is inferred from the business name by
    the API's classifier. Returns the API's {count, limit,
    offset, results, scope} page, newest first. Uses your own
    filings API key; counts against its daily quota."""
    key, err = _require_key(ctx)
    if err:
        return err
    return new_trucking_companies_impl(key, state=state, days=days,
                                       limit=limit)


@mcp.tool()
def trucking_companies_hiring_cdl(
    ctx: Context,
    state: Optional[str] = None,
    days: int = 90,
    limit: int = 25,
) -> dict:
    """New trucking filings in the likely-hiring-cdl-drivers
    segment: new carriers likely to be putting drivers in seats —
    the first call list for driver recruiting, insurance and
    factoring. The segment is a likely-need inference from the
    filing, labeled as such, not a verified job posting. Optional
    state narrows to one state; days is the filing-age window in
    the dataset. Uses your own filings API key."""
    key, err = _require_key(ctx)
    if err:
        return err
    return trucking_companies_hiring_cdl_impl(key, state=state,
                                              days=days,
                                              limit=limit)


@mcp.tool()
def trucking_count_by_state(
    ctx: Context,
    days: int = 90,
) -> dict:
    """How many new trucking filings each covered state produced
    in the window — aim a territory before pulling lists. Makes
    one lightweight count call per state (nine total) under your
    own filings API key; any state whose call fails is reported
    in errors rather than silently counted as zero."""
    key, err = _require_key(ctx)
    if err:
        return err
    return trucking_count_by_state_impl(key, days=days)


try:
    from starlette.responses import JSONResponse

    @mcp.custom_route("/health", methods=["GET"])
    async def _health(request):  # hosted health check (HTTP transport)
        return JSONResponse({
            "status": "ok", "service": "new-trucking-companies-mcp",
            "api_base": API_BASE, "states": STATES,
            "category": TRUCKING_CATEGORY,
            "dataset_records": DATASET_RECORDS,
            "dataset_generated_at": DATASET_GENERATED_AT})
except Exception:  # older SDK without custom_route: hosted check
    pass               # falls back to /mcp; stdio is unaffected


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--transport", choices=["stdio", "streamable-http"],
                    default="stdio")
    try:
        default_port = int(os.environ.get("PORT", "8796"))
    except ValueError:
        default_port = 8796
    ap.add_argument("--port", type=int, default=default_port,
                    help="streamable-http listen port "
                         "(default: PORT env var, else 8796)")
    ap.add_argument("--host", default="127.0.0.1",
                    help="streamable-http bind address")
    args = ap.parse_args()
    if args.transport == "streamable-http":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    print(f"New Trucking Companies MCP server: category "
          f"{TRUCKING_CATEGORY} over {DATASET_RECORDS} records, "
          f"{len(STATES)} states via {API_BASE}, "
          f"transport={args.transport}", file=sys.stderr)
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
