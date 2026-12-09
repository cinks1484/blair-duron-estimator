# Closed Won contract intelligence integration candidate

Status: offline integration specification; not a deployed Zoho workflow. Install the contract-intelligence folder as a Claude skill. Preserve existing job-number assignment and project creation behavior until an authorized release explicitly changes it.

## Event contract
On a persisted CRM Deal transition from any non-Closed Won stage to Closed Won, create a contract review task keyed by immutable deal ID and award revision. Do not trigger on ordinary edits or Closed Lost. Deduplicate repeated delivery. If no contract exists, set WAITING_FOR_CONTRACT and request the GC agreement and exhibits from the assigned estimator/PM. On contract arrival or revision, enqueue review keyed by deal ID, award revision and document version/hash; invalidate prior review approval for changed documents. Reopening a deal must suspend pending work and require revalidation on re-award.

## Required inputs
Deal ID, job number if assigned, GC, project, approved estimate version, proposal, scope/exclusions, drawings/specs/addenda, SOV, projected cash flow, cost baseline, contract and exhibits. Keep missing inputs explicitly unknown; no invented data. Use approved access paths only; do not commit customer documents or secrets.

## Claude invocation
Execute contract-intelligence/SKILL.md in full seven-stage mode for BD Restoration LLC DBA Blair Duron. Compare the awarded contract to the frozen estimate/proposal. Reconcile SOV to awarded contract value and calculate revised gross profit, gross margin and cash flow using supported costs and payment terms. Flag scope creep, schedule compression, retainage, freight/tax, payment conditions, notice deadlines and risk transfer. Output internal report, obligations register, financial reconciliation, proposed redlines, separate GC negotiation draft, counsel questions and decision recommendation.

## Approval and handoff
Statuses: WAITING_FOR_CONTRACT, REVIEW_PENDING, REVIEW_IN_PROGRESS, HOLD, NEGOTIATE, PROCEED_SUBJECT_TO_APPROVAL, APPROVED, FAILED. Only an authorized human may mark APPROVED after verifying review version and resolving or expressly accepting risks. A Claude recommendation is not approval. Preserve original estimate and documents; proposed adjustments are separate. Proposed release gate: no contract execution or mobilization authorization before approval; do not silently alter existing project creation, scheduling or job numbering. On approval hand off obligations, deadlines, accepted scope, SOV and revised budget to PM/accounting. No automatic email sending or signing.

## Integration acceptance scenarios (not yet executed)
- Non-won update: no task. Closed Won transition: one task. Duplicate event: no second task.
- Missing contract: waiting status; arrival resumes review. Missing exhibit: HOLD/partial.
- Revised contract: prior approval invalidated; fresh review required.
- Estimate $100k revenue / $65k cost; contract adds $10k cost without compensation: revised GP $25k and GM 25%; flag below 35% target (example only).
- SOV mismatch: flag and prevent recommendation of unconditional approval.
- Failed Claude invocation: FAILED, retain audit trail, retry safely without duplicate tasks.
- Unauthorized approval: rejected. No customer communication or execution without separate authorization.

Native CRM field mapping, event binding, Claude invocation credentials, durable idempotency store, approval permissions, and live acceptance tests are outstanding. Follow repository release checklist before deployment.
