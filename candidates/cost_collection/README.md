# Cost collection and reconciliation, dry-run integration candidate

## Delivered
A pure Python adapter consumes the existing current owner ledger, preserves all current holds, accepts source-bound candidate cost owners, and exposes material, labor, equipment, consumables, travel, lodging/per diem, freight and direct-charge coverage. It never writes records, enables workflows, grants approval or emits a complete cost/final price. No live UI or API writes were made.

The self-contained synthetic test fixture reconciles exactly to $8,906.30: $7,183.70 material and $1,722.60 regular technician allowances. The other six categories remain null, not $0. Neither known category is represented as complete. This fixture is not a current live verification or a real-job estimate.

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
Run `python -m unittest -v` from this directory. The repository tests use an inline, invented four-owner fixture and no external saved-record receipt. The legacy reconciliation JSON is excluded. Missing final-source fingerprints deliberately retain HOLD_SOURCE_RECHECK. No external services are called.
