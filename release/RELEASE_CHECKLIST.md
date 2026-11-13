# Release checklist

## 1. Freeze and identify

Record exact target organization, application, Development and production destinations. Freeze a candidate with code hashes, schema, workflow bindings, rate/policy version, connection names (never secrets), and native configuration. Capture source before every change. Do not deploy mixed versions or mistake a retained success modal for a fresh test. Re-run affected checks after any patch. Execute the six pending integration probes before the eleven rewires described by the current wrapper handoff; obtain that exact handoff rather than guessing the probes.

## 2. Permissions and company-only access

Use actual approved financial and restricted identities, not an admin simulation. Confirm the intended financial-role assignments against the owner's approved access plan and current configuration. Test the following against the same candidate:

- Authorized company user can open the estimator and only permitted records.
- Restricted company user cannot read financial internals through forms, reports, alternate direct URLs, lookups, APIs, bulk export/print, attachments, related records or error messages.
- Anonymous session and customer/portal identity cannot read the app, records, exports or attachment links. Inspect public publishing and sharing configuration. A known link or sign-in redirect alone is not proof of denial.
- Rate maintenance, approval, permission changes and deployment are separately limited. No unneeded Modify all, View all or export grants. Verify revoked-user/session behavior where supported without disrupting a real user.
- CRM hidden fields do not substitute for Creator authorization. Server code resolves access against the authenticated actor and exact record. Client IDs, email claims and flags cannot grant access.

Fresh permission evidence is still NOT RUN. Inspect actual current profiles rather than assuming past configuration remains effective.

## 3. Client and internal exports

Generate from one exact saved approved, non-stale version. Include client logo and reviewed scope/inclusions/exclusions, one all-inclusive amount per flooring type and reconciled total. Exclude internal cost, labor/material split, hourly rates, burden, margin, risk answers/reasons, raw metadata and hidden calculations. Inspect rendered output and extracted underlying content, document properties, hidden sheets/columns, comments, embedded files and link access. Use distinctive synthetic private sentinels in testing. Also review free text because an allowlist cannot sanitize confidential text values.

Keep the full internal ledger export company-restricted. Confirm all expected rows, counts, IDs, policy/source versions and total components. Test zero applicable cost versus unknown cost, multiple flooring types, stale version, retry, access denial and interrupted generation. Missing data holds the quote rather than exporting an apparently final amount. Repeated generation must not expose orphaned files or publish duplicates.

## 4. Backup and no-loss recovery

Before production changes, capture complete native application definition (including forms/workflows), schema/lookup mappings, permissions, safe connection configuration, all impacted data with pagination, child rows, versions/history, attachments and approved artifacts. Do not store credentials in the backup manifest or repository. Record item counts and hashes and verify the files can be read from approved company storage. Document encryption/access and retention using existing company policy.

Restore into an isolated authorized Development copy. Disable outward emails, webhooks, CRM writes, scheduled jobs and other external effects before exercising the copy. Reconcile every record/child count, immutable ID or explicit ID remapping, lookup, history link, attachment and financial total. Confirm code compiles and representative saved estimates reopen with the same values. A valid hash proves bytes, not recoverability. Record restore duration and scope actually proven.

Rollback: stop the newly changed entry points; capture any new records made since deployment; restore the previous code/configuration in the approved sequence without deleting newer business data; merge/reconcile new records using immutable IDs. Re-run permission, save/reopen and totals checks. Do not overwrite all production data from an older snapshot. Any unrecoverable deletion or destructive restore requires its applicable confirmation separately.

## 5. Minimum sufficient integrated acceptance

Complete the independent acceptance scenarios: representative two-flooring job from CRM through saved review and exports/CRM handoff; post-approval revision/staleness; incomplete-cost/restricted-user denial; workload/calendar boundary case. Verify native compile, six integration probes, exact saved IDs, repeated action idempotency, concurrent edits, cancel/back/reopen, source ownership and penny totals. Capture expected/actual, actor/role, timestamp, build hash, environment, source/evidence location and PASS/FAIL/NOT RUN. Keep financial evidence private.

## 6. Deployment decision

All required gates must pass for the same candidate and target Development configuration, with verified backup/restore and rollback available. An offline-only pass, old evidence or unrun permission gate blocks release. User authorization is conditional on successful minimum sufficient tests; it does not make failed tests optional. Do not treat this document or source-package creation as deployment approval.

After authorized production deployment, perform a bounded non-destructive smoke check of installed code/configuration, access restrictions, save/reopen and approved outputs. Confirm the release identity and audit trail; stop and roll back the changed path if a critical check fails. Report separately what was prepared, tested, installed and released.
