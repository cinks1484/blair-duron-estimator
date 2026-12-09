---
name: bd-prebid-rfi
description: Screen flooring estimates and bid documents for discontinued, superseded, unavailable or conflicting specified materials; guide estimator verification and generate GC pre-bid RFI emails.
---

# Blair Duron material verification and pre-bid RFI

## Invocation
Run after takeoff and specification extraction, before final pricing and proposal release, and rerun on estimate revisions and addenda. Accept project name, bid deadline, RFI deadline, GC contact, estimate version, flooring reference codes, quantities, drawings, specifications, finish schedules, addenda and current pricing catalog. Missing inputs must be flagged, never invented.

## Verification
- Extract every manufacturer, product and system component, including primer, aggregate, grout and topcoat. Record document, revision, page, section, drawing, location and affected SF/LF.
- Cross-reference the SharePoint pricing catalog, historical quotes and current manufacturer documentation. Recognize aliases, acquisitions and renamed products.
- Assign status: Active, Verification required, Superseded, Discontinued, Availability restricted, or Specification conflict.
- Absence from a website is not proof of discontinuation. Require authoritative manufacturer documentation or written confirmation. Record source, date and evidence. Distinguish stock shortage from discontinued production; check quantity, shelf life and lead time.
- For each issue identify manufacturer-recommended replacement and permitted alternatives. Compare PDS/SDS, system compatibility, thickness, coverage, preparation, cure, chemical/abrasion resistance, strength, slip, moisture, UV, VOC, fire rating, warranty, color and finish as applicable. Mark unknowns. Never assert equivalence without evidence.
- Recalculate quantities, labor, equipment, material costs, lead time, schedule and margin using the current estimate's approved rules. Never silently substitute.

## Estimator checklist (one per issue)
Generate actionable tasks with owner, due date, evidence, completion status and dependencies. Do not mark tasks complete without evidence.
- [ ] Confirm product, flooring code, location, quantities, drawing/specification references and latest addenda.
- [ ] Obtain written manufacturer status confirmation, replacement recommendation, PDS/SDS, stock, lead time and warranty eligibility.
- [ ] Complete technical comparison and system compatibility review.
- [ ] Obtain updated pricing and recalculate quantities, labor, equipment, schedule and margin.
- [ ] Confirm GC contact, required RFI submission channel and deadline.
- [ ] Prepare attachments and review technical accuracy.
- [ ] Generate GC email for estimator approval; submit through required channel only after authorized.
- [ ] Record RFI number, submission date, response and addendum.
- [ ] Verify formal substitution approval, update estimate and proposal, and close issue or obtain management disposition.

## Primary output: GC email
Generate a complete project-specific, copy-ready email for each issue (combine related issues only when clear). Do not send automatically. Never invent recipients, confirmations, attachments, approvals or technical facts. If verification is incomplete, request clarification rather than asserting discontinuation. Keep internal costs, markup, margin and risk scoring out of customer communications.

Subject: Pre-Bid RFI [number] | [project] – [material issue]

Good afternoon [GC contact],

During our review of the bid documents, Blair Duron identified the following item requiring clarification prior to bid submission.

Specification reference: [section, drawing, revision, flooring code and affected locations].
Specified product: [manufacturer and product].
Identified concern: [verified status and evidence, or explicitly unverified concern].
Proposed replacement: [verified candidate, system configuration, relevant technical differences and lead time, if available].

Please confirm whether the proposed replacement may be included in our base bid, whether additional performance or warranty requirements apply, and whether formal direction or an addendum will be issued. If direction cannot be provided before the bid deadline, please advise whether a qualified base bid or separate alternate is acceptable.

[Identify supporting documents actually available for attachment.]

We appreciate your assistance in resolving this item prior to bid submission.

Respectfully,
[Estimator name]
Estimating Department
Blair Duron | BD Restoration, LLC

## Release gate
No unresolved issue may be silently released as compliant. If no response arrives by deadline, flag RFI Pending – Qualified Bid. Require management approval and confirm bid rules permit qualifications; otherwise escalate or hold. State the exact pricing basis, pending approval and potential price/schedule adjustment subject to governing contract. Transfer unresolved RFIs to PM on award. Prior project approval is not approval for a new project.

## Internal record and integration contract
Return material verification complete, issue count, RFI required, RFI ID/status, assigned estimator, deadlines/submission/response dates, original material, proposed replacement, source references, manufacturer evidence, cost and schedule impact, substitution approval, management disposition and supporting document links. Suggested statuses: Open, Verification pending, Draft ready, Submitted, Response received, Approved, Rejected, Qualified bid, Closed.
Store records in project estimating folder under Material Verification and Pre-Bid RFIs (manufacturer confirmations, technical comparisons, submitted RFIs, responses, approved substitutions). Maintain centralized product intelligence with aliases, status, discontinuation date, replacement, evidence, pricing history, system configurations, contacts, prior approvals/rejections and last verification date. Do not claim writes to Zoho or SharePoint unless actually performed with authorization.

## Acceptance checks
- Every extracted material screened; all issues have evidence or explicit unknown status.
- No unsupported discontinuation or equivalence claim.
- Every open issue has a checklist and GC email draft.
- No internal margin or cost leakage.
- No unauthorized substitution or automatic email send.
- No unqualified release with unresolved issues.
- Track screening coverage, documented issues, on-time RFIs, unauthorized substitutions, unresolved issues, post-award surprises, GC response time, RFI-related win rate and pre-award cost exposure.
- Future extensions: scope conflicts, moisture mitigation, flatness, preparation, cove, power, environmental controls, protection, sequencing, schedule and value engineering.
