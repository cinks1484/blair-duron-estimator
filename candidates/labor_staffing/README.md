# Labor/staffing integration reference, 13 November 2026

## Delivered
Pure Python bridge with 13 passing regression tests. No live app edits or production deployment. Fixture inputs are synthetic; rate constants require current native policy verification. Run `python -B -m unittest -v`.

## Status and policy

This older active-hour reference is superseded for native integration by the November 10 project-only staffing implementation: eight productive hours plus two included travel/pack-up hours, full paid final day, weekly overtime, dedicated project planning crew and a separate foreman per five technicians. Do not install this reference over that implementation.

The reference uses technician/foreman/assistant-superintendent/superintendent/PE/PM base rates of 58/65/71/86/69/84 with 10% burden. PE coverage is linear up to 100%; PM is proportional above 100,000, capped at 100%. Current approved rate and role policies must be authenticated upstream. Source mixed person/helper hours cannot automatically become technician-only hours.

## Interface and trust boundary
- `plan(source, job)` consumes a qualified versioned production source, matching unit/quantity envelope, explicit technician-hour basis, and reviewed total parallel technician capacity. No arbitrary client approval flags should be trusted: the server adapter must retrieve the reviewed record and site evidence itself. Reject estimator crew overrides.
- With a verified production-only GC window: ceil(technician-hours/(net active hours/day * production days)), bounded by source minimum and reviewed maximum.
- Without a GC window: shortest arithmetic duration within reviewed capacity. This is not a universal productivity optimum or permission to add unlimited crews. Workfront and equipment limits must already be resolved.
- Foremen = ceil(technicians/5), and receive no invented productive credit. Foreman hours = crew count * active elapsed field hours. Productive capacity cannot be scaled without qualification.
- `management_cost` runs ONCE for deduplicated elapsed project time, not independently for every parallel scope. PE/PM are additive. It exposes known costs but withholds complete costs when required inputs are missing.
- Burden is applied once. Source historical loaded payroll and older $38/7% assumptions must not stack on the November rates.

## Remaining release gates
1. Qualified job-specific technician production basis and reviewed parallel-workfront/equipment capacity. Existing historical catalog alone does not establish these.
2. PE/PM revenue basis is pre-insurance, pre-bond and pre-tax revenue. The pricing integration must recost until the revenue-linked inputs agree; this standalone bridge does not implement the fixed-point solver.
3. Assistant superintendent and superintendent triggers/coverage must bind a current approved policy. Older assistant-superintendent 20% and $500k full-time rules exist, but the live mapping was not verified; no automatic default added here.
4. Dated payroll cohort weekly overtime, holiday/weekend/travel and paid-vs-active hours remain separate. No overtime factor is inferred.
5. Cure/dependencies, multitype sequencing and resource reuse must precede final calendar dates. The GC allowed window is not automatically all productive time.
6. Wire to authoritative current Development schema, compile, execute focused live integration probes, verify private access, then publish under parent release procedure. No live write was attempted by this workstream.
