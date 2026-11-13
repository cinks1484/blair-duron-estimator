# Pricing reconciliation reference, 13 November 2026

Status: isolated offline reference and regression tests, NOT installed, NOT source authenticated, NOT a replacement for newer native Jackbook Nov10 artifacts. Focused tests are recorded in test_results.txt. No live UI writes or proposal release.

## Confirmed ordering
1. Complete, deduplicated pre-allowance cost ledger, including genuine internal expenses rather than customer fee amounts.
2. Punch = 3% of that base; risk = assessed rate on exactly the same base. Neither compounds the other.
3. Complete cost = exact base + exact punch + exact risk. Half-up component displays are never fed back into cost or margin. Customer baseline remains source-owned material cost groups marked up 15%, plus labor/equipment/other baseline sell.
4. Minimum pre-fee sell = complete cost / 0.65 rounded upward to cents. Preserve a higher baseline. Shortfall is a separate project adjustment, not labor/material/equipment uplift.
5. Insurance = 2.5% of selected pre-fee sell. Bond = 3.5% of insurance-inclusive prebond sell only if that base is greater than $1,000,000.
6. Material-only tax = 7.25% of material SELL, not project total, labor or other charges. Verified tax removal requires a referenced approval.
7. Reconcile customer total to baseline + project adjustment + insurance + bond + material tax.

PE/PM uses pre-insurance, pre-bond, pre-tax revenue and must be recosted until this agrees. Risk uses that same pre-fee revenue as an explicitly chosen expert default, avoiding fee/tax inflation. If either evaluation used another revenue amount, this module returns REPRICE_REQUIRED with only the next pre-fee input, never a final total. Outer integration must detect nonconvergence, oscillation and multiple valid solutions and withhold release.

## Policy provenance

The ordering and rates above reflect estimator policy discussions from October and November 2026. Project-specific workbook instructions do not replace the application policy. Reconcile this reference with exact current approved policy and native source before installation.

## Expert risk default, configurable and not claimed as historical owner-approved thresholds
Latest owner direction permits filling voids with expertise without blocking build. Five questions cover schedule, substrate, access/protection, coordination, and commercial exposure. Clear=0; explicitly uncertain=1; adverse=2; unanswered is not clear.
Automatic duration points: +1 each when days exceed 5, 15 and 30.
Automatic pre-fee revenue points: +1 each above $50k, $250k, $1m.
Maximum 16 points. Zero points produces 0%; otherwise round up score*10/16 to a whole percent (1–10%). This is monotonic in duration and revenue. All answers, computed factors, score, rate and version remain internal. These exposure bands are expert defaults requiring calibration against completed jobs, not externally validated industry loss probabilities.

## Integration contract
Use calculate(payload). Exact fixture schema is in test_pricing_rules.py. All amount fields accept decimal strings/Decimal, not floats. Every row has unique owner_key, source_ref, allowed kind and explicit exact amount with at most 12 fractional digits. Nonmaterial customer SELL rows must already be cent-rounded; material purchase groups retain precision. An explicit zero needs zero_reason. Caller supplies separate complete expected owner manifests; duplicates or omissions hold. The upstream source binder must prevent semantic duplicate ownership with different labels and must authenticate manifests, dates, coverage, category eligibility, policy references and current approvals. Caller booleans here do NOT confer trust or approve anything.

Risk assessment is explicit, versioned and requires job days and evaluated revenue. assess_risk builds the configurable default. Actual job inputs must not be invented. Internal bond-cost scenario must agree with the customer bond trigger; customer bond/insurance charges are not evidence of actual internal costs. Tax state is explicit. Existing protected quote gate remains authoritative. proposal_projection is only a narrow test projection and always has quote_ready=false.

## Remaining verification
Static reconciliation with the newer native Nov10 snapshot on Jackbook is complete, including its unrounded draft-budget arithmetic; native execution of this reference remains unverified; prove saved-source ownership and category completeness; integrate current staffing/fixed-point solver; compile/execute native Deluge; test saved-estimate revisions, source invalidation, customer privacy and complete proposal. No full-system pass is claimed.

## R2 exact pricing boundary

Contract BD_PRICING_EXACT_COST_R2 accepts decimal strings/Decimal with up to 12 fractional digits, matching cost collection R3 precision. It uses a fixed 80-digit Decimal context so row order and caller Decimal settings cannot affect totals. Maximum 1,000 cost/baseline rows per ledger. The base is the exact sum of costs; punch and risk remain exact through the complete-cost sum and 35% minimum-GM ceiling. Rounded amounts are separate displays. display_rounding_residual makes any cent discrepancy between independently displayed components and the displayed complete total explicit; it is not a new cost.

Material customer pricing preserves the existing documented source-owned purchase groups: each group gets 15% markup and one half-up cent round. The adapter must not split or merge these groups arbitrarily. Cost-owner splitting itself does not change aggregate base/allowances/GM. Fractional nonmaterial customer SELL is rejected because its source-owned rounding boundary has not been defined. This does not prevent fractional internal labor/travel/etc costs.

Combined lodging_per_diem is retained as a distinct internal cost kind, with no invented split. consumables, freight and direct_charges are accepted distinctly. The bridge preserves original collection_category and source provenance; these classifications do not invent tax or sell treatment. Unknown cost, category completeness, scope manifest and source validity remain held.

The cost bridge opts in with target_contract=BD_PRICING_EXACT_COST_R2. Only that exact target removes the obsolete fractional-cost compatibility hold. Default/old consumers retain prior behavior. This never clears source/category/manifest holds or makes cost_complete, ownership_complete, baseline_complete or release_allowed true. Synthetic cross-component tests supply their own explicitly synthetic complete manifests to test arithmetic; that is not evidence of real completeness.

Static native evidence: Nov10 snapshot hash E40F2C05F75111E9D6E3A641AB2FE164CE770FC1D21C25AFBFE4B92E6CE0E9AB, current_draft_job_budget_r1 uses raw base + base*0.03 + riskAmount before its integer-cent GM ceiling; current_punch_component_r2/current_risk_component_r1 expose raw allowances. Native legacy project_adjustment_pricing_r1 uses integer atom bounds, so a deployment adapter must explicitly verify its accepted precision or update/test that boundary. Do not silently truncate 12-digit source costs to the legacy 8-digit atoms.

Also found in that snapshot: current_risk_component_r1 lacks a 0-or-1–10% bound and draft budget permits up to100%; this remains a native integration issue. No native patch or execution claim is made here.
