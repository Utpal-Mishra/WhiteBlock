# Local parking intelligence

The deterministic assistant uses local attributed retrieval and read-only MCP inventory/evidence tools. The bundled corpus (`config/parking_knowledge.json`) contains nine short paraphrased official-source records for Dublin City, Cork City, Wicklow and Kildare. Region labels are filters, not proof of municipal jurisdiction or parking permission. These are contextual source pointers, not copied bye-laws or tariff tables. Verify the current signage and operator terms.

## Run locally

Install `pip install -r requirements-mcp.txt`. Apply existing PostGIS migrations to an authorised database. Supply `DATABASE_URL` using a least-privilege read-only database role via a private environment, never a committed file. Use `python -m api.assistant_web` and open http://127.0.0.1:8081/ locally. The browser service is loopback-only, and is not included in the public Pages site.

CLI: `python -m api.assistant_live_cli "parking duration" --latitude 51.8985 --longitude -8.4756 --duration 120 --region cork`. Supply `--arrival` with an ISO timestamp including UTC offset. Alternate local corpus and rule files are supported via `--documents` and `--rules`. Offline fixture command `python -m api.assistant_cli "parking duration" --duration 120 --documents documents.json --inventory inventory.json` remains supported.

The MCP child explicitly receives the database URL, read-only connection mode and a five-second statement timeout. The assistant bounds the overall search and retrieves access, duration, opening and pricing evidence metadata for up to eight nearby assets. It returns no positive recommendation or availability guarantee.

## Reviewed session rules

`config/reviewed_session_rules.json` is intentionally empty. A trusted operator may add profiles only after manually reviewing the exact asset/source/evidence and rule. Required keys are `parking_id`, `field`, `evidence_id`, `source_url`, `reviewed_on`, `valid_until`, `rule_type`; weekly windows use `field=opening_hours_raw`, `rule_type=weekly_windows`, `windows=[[weekday,start_minute,end_minute]]` (Monday=0). A genuinely prorated flat hourly tariff uses `field=pricing_raw`, `rule_type=flat_prorated_hourly_eur`, `hourly_eur`. Tiered, rounded, holiday, exceptional and overnight tariffs/windows are not supported. Missing, stale, future, ambiguous or truncated evidence fails closed. Never infer eligibility from a cost calculation. Do not commit private rule profiles.

Optional model: set `WHITEBLOCK_LOCAL_MODEL` to an installed Ollama model served on loopback port 11434. It can only reorder existing public source excerpts; the request contains no query, coordinates or internal evidence; all IDs must match exactly or deterministic order is retained. It cannot generate parking claims. No model download, model execution or production model evaluation is claimed.

## Phase 1.5 / Phase 3 diagnostics

The Pages pipeline attempts evidence field presence/duplicate review and chronological availability backtest after current regional data validation. Output files: `web/data/parking_evidence_quality.json` and `web/data/cork_availability_backtest.json`. These reports do not modify asset data, ranking, or candidate lifecycle. Missing input reports explicitly show unavailable/insufficient history. Field presence is not verified evidence. Snapshot counts may overlap; never add them as national totals. The backtest uses a same-capacity expanding holdout with historical mean compared to persistence, error, Brier and calibration; it is not trained production forecasting.

## Verification and release

CI runs targeted rule/retrieval tests, local browser API tests and a synthetic PostGIS-backed MCP integration test; the latter is gated to an isolated test database. Real asset rule review, browser rendering, sufficient observed history, source breadth, licensed imagery and persistent remote hosting remain independent release gates. No private project logs or credentials belong in this repository.
