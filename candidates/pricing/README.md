# Pricing reconciliation reference, 13 November 2026

Status: isolated offline reference and regression tests, NOT installed, NOT source authenticated, NOT a replacement for newer native Jackbook Nov10 artifacts. Eighteen focused tests passed. No live UI writes or proposal release.

## Confirmed ordering
1. Complete, deduplicated pre-allowance cost ledger, including genuine internal expenses rather than customer fee amounts.
2. Punch = 3% of that base; risk = assessed rate on exactly the same base. Neither compounds the other.
3. Complete cost = base + punch + risk. Customer baseline remains source-owned material cost groups marked up 15%, plus labor/equipment/other baseline sell.
4. Minimum pre-fee sell = complete cost / 0.65 rounded upward to cents. Preserve a higher baseline. Shortfall is a separate project adjustment, not labor/material/equipment uplift.
5. Insurance = 2.5% of selected pre-fee sell. Bond = 3.5% of insurance-inclusive prebond sell only if that base is greater than $1,000,000.
6. Material-only tax = 7.25% of material SELL, not project total, labor or other charges. Verified tax removal requires a referenced approval.
7. Reconcile customer total to baseline + project adjustment + insurance + bond + material tax.

PE/PM uses pre-insurance, pre-bond, pre-tax revenue and must be recosted until this agrees. Risk uses that same pre-fee revenue as an explicitly chosen expert default, avoiding fee/tax inflation. If either evaluation used another revenue amount, this module returns REPRICE_REQUIRED with only the next pre-fee input, never a final total. Outer integration must detect nonconvergence, oscillation and multiple valid solutions and withhold release.

## Policy provenance

The ordering and rates above reflect estimator policy discussions from October and November 2026. Project-specific workbook instructions do not replace the application policy. Reconcile this reference with the exact current approved policy and native source before installation.

## Expert risk default, configurable and not claimed as historical owner-approved thresholds
Latest owner direction permits filling voids with expertise without blocking build. Five questions cover schedule, substrate, access/protection, coordination, and commercial exposure. Clear=0; explicitly uncertain=1; adverse=2; unanswered is not clear.
Automatic duration points: +1 each when days exceed 5, 15 and 30.
Automatic pre-fee revenue points: +1 each above $50k, $250k, $1m.
Maximum 16 points. Zero points produces 0%; otherwise round up score*10/16 to a whole percent (1–10%). This is monotonic in duration and revenue. All answers, computed factors, score, rate and version remain internal. These exposure bands are expert defaults requiring calibration against completed jobs, not externally validated industry loss probabilities.

## Integration contract
Use calculate(payload). Exact fixture schema is in test_pricing_rules.py. All amount fields accept decimal strings/Decimal, not floats. Every row has unique owner_key, source_ref, allowed kind and explicit cent-rounded amount. An explicit zero needs zero_reason. Caller supplies separate complete expected owner manifests; duplicates or omissions hold. The upstream source binder must prevent semantic duplicate ownership with different labels and must authenticate manifests, dates, coverage, category eligibility, policy references and current approvals. Caller booleans here do NOT confer trust or approve anything.

Risk assessment is explicit, versioned and requires job days and evaluated revenue. assess_risk builds the configurable default. Actual job inputs must not be invented. Internal bond-cost scenario must agree with the customer bond trigger; customer bond/insurance charges are not evidence of actual internal costs. Tax state is explicit. Existing protected quote gate remains authoritative. proposal_projection is only a narrow test projection and always has quote_ready=false.

## Remaining verification
Reconcile with the newer native Nov10 snapshot on Jackbook before any installation; prove saved-source ownership and category completeness; integrate current staffing/fixed-point solver; compile/execute native Deluge; test saved-estimate revisions, source invalidation, customer privacy and complete proposal. No full-system pass is claimed.
