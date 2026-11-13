# Estimate persistence and proposal integration reference

13 November 2026. OFFLINE TEST ADAPTER ONLY. Seventeen focused tests passed in the original package. The publication-time rerun was blocked before assertions because the read-only workspace could not create its temporary SQLite directory; the repository-relative pricing import adjustment remains to be rerun in a writable test workspace. No live Creator changes, customer sharing, release, production persistence, or end-to-end acceptance is claimed.

## Implemented and exercised
- SQLite transactional revision save, immutable previous versions and originating Deal ID, compare-and-swap current revision, stable request keys, collision rejection, repeat-save replay and reopen.
- Independent review record bound to revision hash and source/policy version manifest. New estimate revisions require a fresh review; old exports and changed dependencies are held.
- Multiple scopes aggregate by stable flooring-type ID, not display name. Group labels must agree. Exact integer-cent totals reconcile with saved total. Scope count means distinct types, not number of areas.
- Customer projection explicitly constructs only customer/project, currency, grouped all-inclusive price, description, inclusions/exclusions and total. It never serializes private source packets, costs, rates, risk reasoning, margins or internal identifiers. HTML escapes text; logo uses embedded image data rather than remote requests.
- Three synthetic scopes / two types, total $17,114.15, reconciled against the Nov13 pricing reference fixture. LVT two scopes combine to $8,000; epoxy $9,114.15. Allocations are explicitly synthetic expected values, not a new allocation policy or source-derived production pricing.

## Native integration contract
Authoritative native snapshot reported by integration/QA is Jackbook's Nov10 `Blair_Duron_Job_Lifecycle (35).ds`, SHA E40F2C05F75111E9D6E3A641AB2FE164CE770FC1D21C25AFBFE4B92E6CE0E9AB. This reference does not independently establish parity with that source. Preserve existing protected saved-source collector, admission, approval, cap/history and permissions. Do not replace them with this reference or trust its caller arguments.

Production wiring must resolve estimate/Deal/scopes/source versions/complete ledger and current policy from saved server records; recompute exact complete total; authenticate financial role and approval; then construct this public shape. The test `reviewer`, dependency map and price strings are fixture transport, not security or proof of source completeness. Customer-entered arbitrary text must receive content review: an allowlist prevents accidental private field serialization but cannot detect secrets deliberately entered into scope description. Bind approved terms and logo asset version to reviewed output snapshot too.

Native transaction/concurrency primitives must be verified rather than assuming SQLite semantics transfer. Publication must recheck latest version/dependencies and authorization atomically and commit one durable artifact identity per estimate/revision/format. Current reference renders deterministic draft HTML but does not implement native artifact creation/retry reconciliation or ACLs. Never mark a pending upload successful; reconcile uncertain outcomes before retrying. Customer artifact attachments and API access must be checked using a real restricted identity.

Grouping requires source-owned amounts already allocated exactly once. Shared charges must be allocated upstream using the approved ownership/allocation mechanism, with cents remainder assigned deterministically. This layer only validates totals; it does not invent per-type allocations or prove every applicable cost was included.

## Remaining logo/render gate

A verified current PNG/JPEG logo is required for branded HTML. No logo assets or source document images are included in this code-only package. The renderer test uses synthetic image bytes and only exercises validation/escaping, not branding fidelity. No actual branded customer proposal was generated or visually approved.

## Remaining acceptance
Native compile/execute, true complete multi-scope source pricing, interview handoff, save/reopen under real identities, protected approval, atomic staleness and duplicate publication protection, actual logo/render/PDF inspection, final all-inclusive amounts versus approved total, internal/private versus client artifact scans, effective permissions, and same-Deal CRM handoff/readback. Production remains unaccepted until independently evidenced.

Run: `python -B -m unittest -v`
