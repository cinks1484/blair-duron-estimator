# Estimate persistence and proposal integration reference

13 November 2026. OFFLINE TEST ADAPTER ONLY. Fifty focused tests passed independently on the exact repository layout, plus 400 independently generated integer allocation cases. No live Creator changes, customer sharing, release, production persistence, or end-to-end acceptance is claimed.

## Implemented and exercised
- SQLite transactional revision save, immutable previous versions and originating Deal ID, compare-and-swap current revision, stable request keys, collision rejection, repeat-save replay and reopen.
- Independent review record bound to revision hash and source/policy version manifest. New estimate revisions require a fresh review; old exports and changed dependencies are held.
- Multiple scopes aggregate by stable flooring-type ID, not display name. Group labels must agree. Exact integer-cent totals reconcile with saved total. Scope count means distinct types, not number of areas.
- Customer projection explicitly constructs only customer/project, currency, grouped all-inclusive price, description, inclusions/exclusions and total. It never serializes private source packets, costs, rates, risk reasoning, margins or internal identifiers. HTML escapes text; logo uses embedded image data rather than remote requests.
- Three synthetic scopes / two types, total $17,114.15, reconciled against the Nov13 pricing reference fixture. LVT two scopes combine to $8,000; epoxy $9,114.15. Allocations are explicitly synthetic expected values, not a new allocation policy or source-derived production pricing.

## Native integration contract
Authoritative native snapshot reported by integration/QA is Jackbook's Nov10 `Blair_Duron_Job_Lifecycle (35).ds`, SHA E40F2C05F75111E9D6E3A641AB2FE164CE770FC1D21C25AFBFE4B92E6CE0E9AB. This reference does not independently establish parity with that source. Preserve existing protected saved-source collector, admission, approval, cap/history and permissions. Do not replace them with this reference or trust its caller arguments.

Production wiring must resolve estimate/Deal/scopes/source versions/complete ledger and current policy from saved server records; recompute exact complete total; authenticate financial role and approval; then construct this public shape. The test `reviewer`, dependency map and price strings are fixture transport, not security or proof of source completeness. Customer-entered arbitrary text must receive content review: an allowlist prevents accidental private field serialization but cannot detect secrets deliberately entered into scope description. Bind approved terms and logo asset version to reviewed output snapshot too.

Native transaction/concurrency primitives must be verified rather than assuming SQLite semantics transfer. Publication must recheck latest version/dependencies and authorization atomically and commit one durable artifact identity per estimate/revision/format. Current reference renders deterministic draft HTML and exercises a local test outbox, but does not implement native artifact creation/retry reconciliation or ACLs. Never mark a pending upload successful; reconcile uncertain outcomes before retrying. Customer artifact attachments and API access must be checked using a real restricted identity.

Grouping requires source-owned amounts already allocated exactly once. Shared charges must be allocated upstream using the approved ownership/allocation mechanism, with cents remainder assigned deterministically. The persistence/projection layer validates totals. The separate allocation module below applies an explicit configurable default to supplied eligible types and authenticated upstream ownership inputs; neither proves every applicable cost was included.

## Remaining logo/render gate

A verified current PNG/JPEG logo is required for branded HTML. No logo assets or source document images are included in this code-only package. Synthetic image bytes test validation/escaping, not branding fidelity. No actual branded customer proposal was visually approved.

## Remaining acceptance
Native compile/execute, true complete multi-scope source pricing, interview handoff, save/reopen under real identities, protected approval, atomic staleness and duplicate publication protection, actual logo/render/PDF inspection, final all-inclusive amounts versus approved total, internal/private versus client artifact scans, effective permissions, and same-Deal CRM handoff/readback. Production remains unaccepted until independently evidenced.

Run: `python -B -m unittest -v`

## Independent QA race correction
Independent review reproduced a revision changing between preview read and output construction. Review and preview now each use one BEGIN IMMEDIATE transaction around the entire read/check/write or projection operation, with rollback on failure. Commit is the linearization point. A second SQLite connection cannot commit a revision during those operations. Two deterministic interleaving regression tests exercise that exact boundary for both preview and review. A failed preview also proves transaction release. The earlier race-only revision passed 21 tests.

This fixes the local snapshot race, not external publication: a revision can change immediately after COMMIT, as with any returned snapshot. The output remains a non-releasing draft. Native publication must execute its current-version/dependency/ACL validation and durable artifact/outbox creation in one transaction, and dispatch must revalidate or cancel superseded pending artifacts. Do not pass a preview response to a customer-send API as an approval receipt. No native publish implementation or atomic cross-service guarantee is claimed.

The draft renderer now includes the requested standard warning for interruptions by other trades, changed conditions or scope changes requiring a written change order and schedule adjustment. Production proposal language remains subject to the existing approved template.

## Test outbox extension: 28 tests
The reference now separates the customer projection from a private envelope containing estimate ID, immutable revision/hash, source/policy dependencies, public-content hash and format version. `enqueue_draft` atomically checks the protected test review/freshness state and creates one deterministic outbox identity. Repeated enqueue does not create duplicates. A later save cancels queued artifacts for earlier revisions in that same save transaction.

`dispatch_test` revalidates current head, review, dependencies and payload/envelope integrity inside one BEGIN IMMEDIATE transaction before simulated consumption. Changed dependencies or tampered content cancel the queued artifact. Repeated consumption returns the historical test outcome without executing again. Concurrent saves cannot commit between the freshness check and simulated consumption. A previously returned preview cannot bypass a fresh enqueue check.

Every response remains `publishable=false`, `release_allowed=false`; test dispatch explicitly reports `external_send_performed=false`. No stale artifact is granted publication authority. A `dispatched_test` status is immutable historical evidence of a simulated consume, NOT a statement that the old revision is still current. Pending stale items are cancelled; historical consumed entries remain for audit.

This extension exercises an outbox design locally, not actual network delivery or Creator transactions. Dependencies are supplied by the test caller and must be read through a trusted versioned native source snapshot in production. Logo/template/approved terms versions must also enter the production envelope. An external send can never be made atomic with SQLite merely by wrapping it in this transaction. Production needs an explicit dispatch protocol and uncertainty/reconciliation handling; no external integration is wired here.

## Deterministic shared-charge allocation reference
`allocation.py` adds an explicit expert default for shared SELL components: proportional allocation over the upstream supplied pre-fee baseline cents of declared eligible flooring types. Each owner is allocated separately using exact integer arithmetic; fractional penny remainders go largest-first, ties by stable type ID. This is a configurable expert allocation convention, not an asserted historical owner-approved policy. Source eligibility, baseline weights and scope applicability must be resolved upstream; this function never infers them from names or creates missing scope. Shared internal costs remain in the upstream ownership ledger and are not added again here.

The module accepts exactly baseline sell, project adjustment, insurance, bond and material tax boundaries. Each component sum must equal the pricing module's corresponding final boundary, and the complete sum must equal the final customer total. Direct component ownership is preserved; shared tax is rejected because material tax belongs to actual taxable material owners. Upstream tax-owner rounding must reconcile exactly to the pricing tax boundary. Negative credits, mutually exclusive options and unselected alternates must be resolved before this seam, not silently treated as positive additions.

Every owner requires unique identity, source reference/version, ownership, exact cents and an explicit reason for zero. Eligible shared weights must be declared and have positive total; zero-weight types receive zero. Missing scopes, unknown type IDs, duplicate or incomplete manifests, sub-cent/negative values and mismatched pricing totals hold. Different labels concealing the same economic cost are still an upstream semantic deduplication responsibility. Caller manifests and prices do not authenticate themselves.

Output provides per-type all-inclusive totals plus a separate private allocation trace. The trace is never copied into the customer projection. An integration regression saves allocated prices, reviews/reopens them and confirms the client projection excludes source metadata. Seventeen allocation tests include 200 deterministic randomized penny reconciliations, one-cent ties, row order changes, direct tax, missing ownership/scope and boundaries. That earlier allocation revision passed 45 combined tests before the corrections below. This extends the local reference only; native integration and customer release remain unimplemented.

## Allocation QA corrections: 50 combined tests
Independent review found that the initial shared weights were not enforced against the stated baseline policy and that Decimal global context could break exact-cent parsing. Both are corrected. `reviewed_baseline_by_type` is now mandatory for every type; every declared eligible shared weight must equal that type's reviewed baseline cents, and the baseline manifest must reconcile to the baseline SELL allocations actually present. Altered weights or a forged manifest fail closed. Eligibility remains explicit, never guessed. The manifest is a test transport, not authenticated approval.

Money parsing/formatting is now integer-only and independent of Decimal precision and traps. Accepted input is a nonnegative plain decimal string with zero, one or two fractional digits, within the $100,000,000 bound. Exponents, signs, whitespace, grouping separators and sub-cent strings are rejected rather than rounded. Regression tests cover the exact altered-weight scenario, coordinated forged manifest, missing manifest, low precision with Inexact/Rounded traps and upper-bound pennies. Combined suite: 50 tests pass locally.
