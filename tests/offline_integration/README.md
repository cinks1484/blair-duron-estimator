# Synthetic offline integration smoke

Candidate test-only addition based on private repository main
`a413f02a8ec1430ac38939fcccfa4de396ad4173` (13 November 2026).
No production source changes or dependencies. No real customer records, catalog
prices, credentials, live CRM reads/writes, browser interactions or deployments.

Run all seven Python suites from the repository root:

    python -B tests/run_offline.py

Run only the new suite from this directory:

    python -B -m unittest -v

## New coverage

The invented fixture follows three installation areas across two flooring types:

1. CRM mapping and exact Deal/Job lookup identity, with no billing-address fallback.
2. Source-tied translation of only the candidate's GC-conflict boolean expression,
   plus explicitly synthetic interview-to-staffing wiring. The complete Deluge
   interview is not executed.
3. The repository's older active-hour staffing preview: three LVT technicians,
   two epoxy technicians, one separate foreman per type and 16 parallel elapsed
   active hours. One project management owner avoids double counting elapsed time.
4. Decimal-string cost snapshot write/reopen in local JSON, collection and exact
   transport preserving $100.004 consumables and $70.005 freight. All eight cost
   categories are represented. JSON is not native saved-record evidence.
5. Test-only bounded revenue recosting against the pricing reference. An independent
   rational-arithmetic oracle proves the fixture has exactly one cent fixed point.
6. Pricing boundaries feed the allocation reference, followed by SQLite revision
   save/reopen, independent test review, grouped customer projection and draft HTML.
7. Idempotent save/enqueue/simulated dispatch, source invalidation, changed-cost new
   revision, cancellation of stale pending artifacts, immutable historical records,
   mandatory fresh review and unchanged originating Deal identity.
8. Private-field canary tests, source/missing-cost rejection, conflict rejection,
   allocation mismatch and an explicit offline-evidence release rejection.

The fixture converges from $9,000.00 to $16,855.08 pre-fee revenue. Synthetic management
cost is $204.68809152; complete cost with punch is $10,955.7980042656. Insurance is
$421.38 and material-only tax is $166.75. Total is **$17,443.21**, allocated to
synthetic epoxy at $6,616.34 and synthetic LVT at $10,826.87. This is arithmetic test
data, not a customer estimate, approved price or production staffing policy.

## Important non-bridged boundary

The cost collector intentionally never certifies category completeness. Its exact
transport retains those holds and completeness flags remain false. Passing transport
straight to pricing remains held. Only a separate, explicitly synthetic arithmetic
input supplies the complete manifests from fixture.json. It refuses extra source,
ownership or precision holds and never mutates or removes the original holds.
This does **not** implement the missing protected native source/approval adapter.

The old staffing reference can produce repeating decimals. A second case changes
epoxy to 200 SF at 0.2 technician-hours/SF, with a two-day, eight-hour window: three
technicians imply 13.333... foreman hours and $953.333... foreman cost. Collection
rejects that cost with `HOLD_COST:labor:epoxy:foreman` rather than silently rounding.
The smoke test asserts the hold. Native payroll ownership and an approved rounding
boundary, or another exact representation, must resolve this before integration.
Do not install or expand the superseded staffing helper as the current native model.

## Acceptance limits

- Fifteen new Python integration tests pass; 154 existing Python tests also pass.
- The checked-in PowerShell expression suite was not rerun because `pwsh` was not
  available. The source-tied expression cases are Python checks only.
- The whole Deluge interview, current Nov10 paid-day/weekly-OT staffing, six native
  probes, workflow bindings, source authentication, native transactions, actual
  permission enforcement, real saved/reopened estimates and recovery remain untested.
- A tiny synthetic PNG exercises the HTML function only. It is not the company logo,
  browser/PDF visual acceptance or an authorized customer artifact.
- SQLite simulated dispatch performs no external send. Offline green cannot mark
  native gates PASS or grant release. The original source packages are unchanged.
