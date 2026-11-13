# Cost collection and reconciliation, dry-run integration candidate

## Delivered
A pure Python adapter consumes the existing current owner ledger, preserves all current holds, accepts source-bound candidate cost owners, and exposes material, labor, equipment, consumables, travel, lodging/per diem, freight and direct-charge coverage. It never writes records, enables workflows, grants approval or emits a complete cost/final price. No live UI or API writes were made.

The inline invented four-owner test fixture reconciles exactly to $8,906.30: $7,183.70 material and $1,722.60 regular technician allowances. The other six categories remain null, not $0. Neither known category is represented as complete. This fixture is not a current live verification or a real-job estimate.

## Integration boundary
Call `collect(snapshot, additional_rows, final_source_fingerprint)` once after the estimator's existing current-ledger collector. Do not call from each scope save. Capture sources before collection and recheck once at the end. A matching supplied fingerprint is only drift detection, not proof of source authenticity or atomicity. Missing/mismatched rechecks stay held. Do not feed this diagnostic known subtotal to the final pricing kernel.

Additional candidates must identify the same estimate and captured source fingerprint, a stable owner key, category, source reference/fingerprint, cost, unique physical/economic resource keys and obligations covered. Store prices as decimal strings. Repeat identical owner rows are idempotent. Conflicting owners or overlapping resource/coverage claims are removed from the known subtotal and held for reconciliation. Included components belong to their existing parent owner and must not become extra candidates.

Candidate schema example (synthetic only):

    {"owner_key":"job:freight:shipment1", "category":"freight", "cost":"123.45",
     "estimate_id":"same saved estimate", "collection_source_fingerprint":"same capture",
     "source_reference":"supplier quote line / shipment ID", "source_fingerprint":"source hash",
     "cost_resource_keys":["shipment:1:freight"], "covers":["job:shipment1_freight"]}

## Provider requirements to wire next
- Material: reuse current package-rounded material owners; do not add raw adhesive allowance or replacement delta again.
- Labor: reuse current regular allowances only as partial evidence. Dated payroll, internal OT/travel, supervision and paid capacity need distinct ownership. Customer labor sell is not payroll cost; source person-hours are not crew-hours.
- Equipment: cost equipment physical units/dates once; separate mobilization and operator labor. Customer equipment charges are not internal cost.
- Consumables: preserve existing included/shared consumables; only separate incremental approved items.
- Travel: separate paid travel wages from vehicles, mileage, tolls, airfare and other nonwage travel. One economic resource cannot occur in both.
- Lodging/per diem: explicit person-night/day quantities and rates with shared hotel-room ownership; avoid overlap with historical nonwage travel pools.
- Freight: shipment/tier-owned supplier cost, not material markup, with explicit inclusion if a supplier price already includes it. Do not reuse historical job-specific freight as a default.
- Direct charges: identify permits, disposal, subcontractors, supplier taxes/fees and other charge owners individually. Customer tax and commercial fees stay in their own downstream policies.

Design assumptions fill workflow gaps; they do not invent evidence-backed cost amounts or convert an unknown cost into an exclusion. Provider connection and full-category completion are intentionally not claimed by this adapter. Existing saved ownership/review routes must be re-read before live integration; old fixture files cannot prove current saved function contents.

## Verification
Run `python -m unittest -v` from this directory. Repository tests read only their inline synthetic fixture. Raw retained reconciliation data is excluded. Missing final-source fingerprints deliberately retain HOLD_SOURCE_RECHECK. No external services are called.

## Earlier R2 precision and legacy-target behavior
Owner `cost` and `unrounded_decimal` preserve the input decimal value exactly. Category `known_cost_unrounded` and `known_cost_subtotal_unrounded` aggregate exact owner values. Currency-display fields round only after summation using half-up. Thus two $0.004 owners remain $0.008 exact and display $0.01, not $0.00. Category display totals need not sum to the displayed project subtotal; use exact values for reconciliation. Already rounded source owner amounts remain unchanged. No new purchasing, material markup, tax or pricing rounding policy is authorized by this diagnostic display convention.

`pricing_bridge.pricing_cost_transport(result)` carries each stable owner, source reference/fingerprint, physical resource identity and coverage into pricing transport. Material/labor/equipment/travel keep their names; consumables/freight/direct charges map to pricing `other`, without changing markup or tax treatment. Combined lodging/per-diem owners require a source-provided `pricing_kind` of lodging or per_diem; the bridge does not invent a split.

Legacy/default pricing targets require cent-valued owners. The exact opt-in target described below accepts fractional costs. Fractional costs are therefore transported without rounding and explicitly held for an approved boundary, not silently modified to satisfy that candidate. Observed owners are not used to invent an expected manifest: `expected_cost_owners` stays null until an independently captured complete scope manifest is supplied by a future protected integration. Complete-cost, baseline, ownership and release flags remain false. Separate sell/baseline inputs are not inferred from cost. Explicit zero pricing entries need a source reason. Foreign-scope candidate rows are rejected.

The earlier revision passed 25 tests, including the fractional-cent regression, pricing category crosswalk, scope membership, missing cost, duplicate ownership and non-self-certifying manifest behavior. This remains offline reference work with no native changes.

### R2 hardening
Optional `covers` is normalized to an empty list in canonical rows so transport cannot fail on an omitted coverage field. Individual amounts above USD100,000,000 or beyond 12 decimal places are held rather than truncated or allowed to crash display rounding. An invalid baseline subtotal is held. New candidate binary floats are rejected: use decimal strings. Historical JSON numeric fixture values retain the legacy `Decimal(str(value))` interpretation only; this cannot recover precision already lost by a JSON decoder, so native extraction should use decimal strings (or `json.load(..., parse_float=Decimal)` with compatible serialization). Exact native parity is not claimed for legacy float fixtures.

### Exact pricing opt-in transport
`pricing_cost_transport(result, target_contract='BD_PRICING_EXACT_COST_R2')` now opts into the matching exact-cost pricing contract. It preserves category names (including consumables, freight and direct_charges), carries combined lodging_per_diem without inventing a split, and does not add the legacy fractional-cent boundary hold for accepted up-to-12-decimal costs. The default or any unrecognized target retains old cents-only/split behavior. Existing source, category-completeness, zero-reason and independent-manifest holds are never removed, and all completeness/release flags remain false. This is arithmetic transport, not native integration or proof of matching deployed pricing. The later context-isolation section below describes the current combined version; earlier cross-boundary checks passed before that hardening.

### Deterministic decimal context
Collection and pricing transport now isolate an explicit 80-digit Decimal context, including traps, rather than inheriting caller precision or rounding/trap settings. At most 1,000 candidate plus retained owner rows are accepted in one capture; larger captures return a row-limit hold and no subtotal. This bounds exact arithmetic at the permitted per-owner amounts/precision. Regression tests cover low caller precision with Inexact/Rounded traps enabled. 35 cost tests pass; 33 current pricing tests pass together.
