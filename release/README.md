# Estimator release controls and code handoff

Status: NOT RELEASE-ACCEPTED. These are offline tools and operating instructions, not installed Zoho security controls. No live permissions, records, exports or production configuration were changed by this workstream.

## Source and completeness

The canonical source export is `Blair_Duron_Job_Lifecycle (35).ds`, SHA-256 `e40f2c05f75111e9d6e3a641ab2fe164ce770fc1d21c25afbfe4b92e6ce0e9ab`. Its SHA-256 was independently verified before extracting the interview candidate. The current integration handoff still requires six native probes before eleven workflow rewires. InterviewFix20261113 is a pending surgical patch, not an installed release.

The private repository currently contains the reviewed interview candidate and these release helpers. A proposed 478-function baseline has not been generated or uploaded. No complete application backup is included. Any future sanitized baseline must distinguish original function hashes from redacted copies, omit actual authorization email literals, and require verified explicit owner configuration before native deployment. Never activate a placeholder as an authorization rule, infer access from email domain, or copy a broad default Write profile.

Keep the raw source export and complete dependency/record backup separate from a sanitized code repository, inside authorized company storage. A source-only repository cannot restore a working Creator application or its data. Sanitized source can still expose business logic; keep its repository private and restrict membership to the approved company team. Do not add records, customer material, pricing catalogs, access tokens, execution receipts or raw screenshots to Git history. Review all content and collaborators before the first push. Privacy changes and collaborator grants need the applicable authorization.

## Files and execution

- `release_controls.py`: pure Python standard-library release evidence gate, explicit client-output projection, byte-level backup manifest/restore verification. It makes no network calls or external changes.
- `test_release_controls.py`: synthetic regression tests for missing/stale/offline evidence, unauthorized/stale exports, extra fields, invalid money, duplicate flooring types, mismatch totals, backup corruption, missing files, traversal and symlinks.
- `test_results.txt`: 11 tests passed locally; this proves only these helper contracts.
- `RELEASE_CHECKLIST.md`: required native checks and rollback procedure.
- `release_evidence.json`: explicit NOT RUN native gate template. It must not be changed to PASS without fresh observed evidence for the exact candidate.

Run from this directory: `python -m unittest -v`. No third-party dependencies are required. `release_ready` is an evidence completeness helper, not an evidence authenticator: a person must verify each observation, timestamp, identity and build hash. It cannot establish that evidence is truthful, fresh enough, signed or sufficient by itself.

`client_projection` is a reference output contract, not a complete proposal renderer. Authorization and approved version must come from the server, never request flags. The allowlist drops arbitrary internal keys, but cannot tell whether supposedly public scope text contains copied private pricing. Review public text and inspect every generated file's underlying text, metadata, hidden cells, attachments and links. Logo rendering and actual PDF/spreadsheet production remain native acceptance tasks.

`manifest` hashes an explicit inventory; omissions remain possible. `verify_restore` compares listed file bytes only. Neither backs up Zoho, reconstructs lookups, verifies record counts, nor tests workflows. A successful native restore into isolated Development with cross-record and calculation reconciliation is mandatory. Do not run restore against production as a test.

## Related component work

The interview and CRM launch folders contain separate candidates with explicit compatibility and installed-status limits. Native integrated acceptance remains required. No collection of local passes substitutes for saved/reopened native workflow, permission and output acceptance.
