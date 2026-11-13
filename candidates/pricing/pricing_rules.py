"""Offline pricing reconciliation. Never authenticates sources or authorizes release.
Caller must obtain protected saved-source receipts; booleans here are test transport.
Rates are decimals, amounts are USD strings or Decimal, never binary floats.
"""
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING, InvalidOperation, localcontext, Context, DivisionByZero, Overflow

class Hold(ValueError):
    pass

def num(value, name):
    if isinstance(value, (bool, float)) or value is None:
        raise Hold('MISSING_OR_INVALID_' + name)
    try:
        n = D(value)
    except (InvalidOperation, TypeError, ValueError):
        raise Hold('MISSING_OR_INVALID_' + name)
    if not n.is_finite() or n < 0 or n > D('100000000'):
        raise Hold('MISSING_OR_INVALID_' + name)
    if n.as_tuple().exponent < -12:
        raise Hold('UNSUPPORTED_PRECISION_' + name)
    return n

def money(n):
    return n.quantize(D('.01'), rounding=ROUND_HALF_UP)

def required(data, name):
    value = data.get(name)
    if not isinstance(value, str) or not value.strip():
        raise Hold('MISSING_' + name)
    return value

def ledger(rows, expected, *, kinds, prefix):
    if not isinstance(rows, list) or not rows or not isinstance(expected, list) or not expected:
        raise Hold('MISSING_' + prefix + '_MANIFEST')
    if any(not isinstance(k, str) or not k for k in expected) or len(set(expected)) != len(expected):
        raise Hold('INVALID_' + prefix + '_MANIFEST')
    if len(rows) > 1000 or len(expected) > 1000:
        raise Hold('BOUND_' + prefix + '_MANIFEST')
    seen = set()
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise Hold('INVALID_' + prefix + '_ROW')
        key = required(row, 'owner_key')
        if key in seen:
            raise Hold('DUPLICATE_' + prefix + '_OWNER')
        seen.add(key)
        required(row, 'source_ref')
        kind = row.get('kind')
        if kind not in kinds:
            raise Hold('INVALID_' + prefix + '_KIND')
        value = num(row.get('amount'), prefix + '_AMOUNT')
        if prefix == 'BASELINE' and kind != 'material_purchase' and money(value) != value:
            raise Hold('UNROUNDED_' + prefix + '_SELL_AMOUNT')
        if value == 0:
            required(row, 'zero_reason')
        result.append((key, kind, value))
    if seen != set(expected):
        raise Hold('INCOMPLETE_' + prefix + '_MANIFEST')
    return result

COST_KINDS = {'material', 'labor', 'equipment', 'travel', 'lodging', 'per_diem',
              'supervision', 'other', 'internal_insurance', 'internal_bond',
              'lodging_per_diem', 'consumables', 'freight', 'direct_charges'}
BASELINE_KINDS = {'material_purchase', 'labor', 'equipment', 'other'}


PRICING_CONTRACT = 'BD_PRICING_EXACT_COST_R2'


def calculate(p):
    # Fixed high precision makes source order and ambient Decimal context irrelevant.
    with localcontext(Context(prec=80, rounding=ROUND_HALF_UP,
                              Emin=-999999, Emax=999999, capitals=1, clamp=0,
                              traps=[InvalidOperation, DivisionByZero, Overflow])):
        return _calculate(p)


def _calculate(p):
    """Reconcile one complete cost scenario. Outer solver must recost PE/PM and risk
    against selected_pre_fee_sell until these evaluated revenue inputs agree.
    No silent zero, no punch/risk already in cost, no fee already in baseline.
    See README for schema and unresolved source-policy bindings.
    """
    out = dict(contract=PRICING_CONTRACT, status='HOLD', holds=[], arithmetic_available=False,
               quote_ready=False, release_allowed=False, source_authenticated=False,
               records_written=False, customer_total_with_material_tax=None)
    try:
        required(p, 'receipt_ref')
        required(p, 'policy_ref')
        for key in ('cost_complete', 'baseline_complete', 'ownership_complete', 'versions_current'):
            if p.get(key) is not True:
                raise Hold('UNCONFIRMED_' + key)
        costs = ledger(p.get('cost_rows'), p.get('expected_cost_owners'), kinds=COST_KINDS, prefix='COST')
        baseline = ledger(p.get('baseline_rows'), p.get('expected_baseline_owners'), kinds=BASELINE_KINDS, prefix='BASELINE')
        risk = p.get('risk')
        if not isinstance(risk, dict):
            raise Hold('MISSING_RISK_ASSESSMENT')
        required(risk, 'assessment_ref')
        required(risk, 'policy_ref')
        required(risk, 'reasoning_internal')
        if risk.get('reviewed') is not True:
            raise Hold('UNCONFIRMED_RISK_ASSESSMENT')
        rate = num(risk.get('rate'), 'RISK_RATE')
        if rate != 0 and not D('.01') <= rate <= D('.10'):
            raise Hold('RISK_RATE_OUTSIDE_ZERO_OR_ONE_TO_TEN_PERCENT')
        if rate == 0 and risk.get('no_risk_confirmed') is not True:
            raise Hold('UNCONFIRMED_NO_RISK')
        days = num(risk.get('job_days'), 'RISK_JOB_DAYS')
        if days <= 0:
            raise Hold('INVALID_RISK_JOB_DAYS')
        risk_revenue = num(risk.get('evaluated_pre_fee_revenue'), 'RISK_REVENUE')
        staffing_revenue = num(p.get('staffing_evaluated_pre_fee_revenue'), 'STAFFING_REVENUE')
        base_cost = sum((v for _, _, v in costs), D('0'))
        if base_cost <= 0:
            raise Hold('ZERO_PROJECT_COST')
        punch_raw = base_cost * D('.03')
        risk_raw = base_cost * rate
        complete_cost = base_cost + punch_raw + risk_raw
        punch = money(punch_raw)
        risk_cost = money(risk_raw)
        material_purchase = sum((v for _, k, v in baseline if k == 'material_purchase'), D('0'))
        ledger_material = sum((v for _, k, v in costs if k == 'material'), D('0'))
        if material_purchase != ledger_material:
            raise Hold('MATERIAL_COST_BASELINE_MISMATCH')
        material_sell = sum((money(v * D('1.15')) for _, k, v in baseline if k == 'material_purchase'), D('0'))
        base_sell = material_sell + sum((v for _, k, v in baseline if k != 'material_purchase'), D('0'))
        floor = (complete_cost / D('.65')).quantize(D('.01'), rounding=ROUND_CEILING)
        selected = max(base_sell, floor)
        adjustment = selected - base_sell
        insurance = money(selected * D('.025'))
        prebond = selected + insurance
        bond_applies = prebond > D('1000000')
        bond = money(prebond * D('.035')) if bond_applies else D('0.00')
        if type(p.get('reviewed_bond_cost_scenario')) is not bool or p['reviewed_bond_cost_scenario'] != bond_applies:
            raise Hold('REPRICE_INTERNAL_BOND_COST_SCENARIO')
        tax_state = p.get('tax_state')
        if tax_state not in ('default', 'approved_removed', 'restored_default'):
            raise Hold('UNCONFIRMED_TAX_STATE')
        if tax_state == 'approved_removed':
            required(p, 'tax_removal_approval_ref')
        tax = D('0.00') if tax_state == 'approved_removed' else money(material_sell * D('.0725'))
        total = prebond + bond + tax
        if total > D('100000000'):
            raise Hold('TOTAL_BOUND')
        if risk_revenue != selected or staffing_revenue != selected:
            out.update(status='REPRICE_REQUIRED', holds=['REPRICE_REVENUE_LINKED_COSTS'],
                       next_pre_fee_revenue=selected)
            return out
        out.update(status='ARITHMETIC_ONLY_NOT_ADMISSION', arithmetic_available=True,
                   pre_allowance_cost=base_cost, punch_base=base_cost, risk_base=base_cost,
                   punch_cost=punch, risk_cost=risk_cost, complete_estimated_cost=complete_cost,
                   pre_allowance_cost_display=money(base_cost),
                   punch_cost_unrounded=punch_raw, risk_cost_unrounded=risk_raw,
                   complete_estimated_cost_display=money(complete_cost),
                   display_rounding_residual=money(complete_cost)-(money(base_cost)+punch+risk_cost),
                   rounding_policy='EXACT_COST_THROUGH_ALLOWANCES_AND_MARGIN_DISPLAY_HALF_UP',
                   material_purchase_cost=material_purchase, material_sell=material_sell,
                   baseline_pre_fee_sell=base_sell, minimum_pre_fee_sell=floor,
                   project_margin_adjustment=adjustment, selected_pre_fee_sell=selected,
                   staffing_revenue_basis=selected, risk_revenue_basis=selected,
                   insurance_customer_charge=insurance, insurance_inclusive_prebond_sell=prebond,
                   bond_applies=bond_applies, bond_customer_charge=bond,
                   material_tax_base=material_sell, material_tax_customer_charge=tax,
                   customer_total_with_material_tax=total,
                   reconciliation_residual=total-(base_sell+adjustment+insurance+bond+tax),
                   internal_risk_assessment_ref=risk['assessment_ref'])
    except Hold as exc:
        out['holds'].append(str(exc))
    return out


def proposal_projection(result):
    """Narrow non-releasing projection: risk answers, scores and reasoning excluded.
    Production proposal still needs independent protected quote/release checks.
    """
    return {'quote_ready': False, 'release_allowed': False,
            'customer_total_with_material_tax': result.get('customer_total_with_material_tax')
            if result.get('arithmetic_available') is True else None}

RISK_POLICY_VERSION = 'expert_default_20261113_r1'
RISK_QUESTIONS = {
    'schedule': 'Is the installation window confirmed and achievable without unusual acceleration?',
    'substrate': 'Are substrate, moisture and preparation conditions verified and covered?',
    'access': 'Are access, occupied-area and protection requirements known and manageable?',
    'coordination': 'Are scope, sequencing and other-trade responsibilities clear?',
    'commercial': 'Are payment terms, retainage and contractual exposure understood and acceptable?',
}


def assess_risk(answers, *, job_days, pre_fee_revenue, assessment_ref):
    """Expert default, not represented as owner-approved historic thresholds.
    Each answer: clear=0, uncertain=1, adverse=2. Unanswered never means clear.
    Points: question sum + duration band (0..3) + pre-fee revenue band (0..3).
    Zero points => 0%; otherwise ceil(points*10/16) percent, capped at 10%.
    Longer duration/revenue never lower the rate; price iteration remains required.
    """
    if not isinstance(answers, dict) or set(answers) != set(RISK_QUESTIONS):
        raise Hold('INCOMPLETE_RISK_ANSWERS')
    scores = {'clear': 0, 'uncertain': 1, 'adverse': 2}
    if any(v not in scores for v in answers.values()):
        raise Hold('INVALID_RISK_ANSWER')
    days = num(job_days, 'RISK_JOB_DAYS')
    revenue = num(pre_fee_revenue, 'RISK_REVENUE')
    if days <= 0 or revenue <= 0:
        raise Hold('INVALID_RISK_EXPOSURE')
    required({'assessment_ref': assessment_ref}, 'assessment_ref')
    duration_points = sum(days > D(x) for x in ('5', '15', '30'))
    revenue_points = sum(revenue > D(x) for x in ('50000', '250000', '1000000'))
    points = sum(scores[v] for v in answers.values()) + duration_points + revenue_points
    pct = int((D(points) * 10 / 16).to_integral_value(rounding=ROUND_CEILING))
    return dict(assessment_ref=assessment_ref, policy_ref=RISK_POLICY_VERSION,
                policy_status='EXPERT_DEFAULT_CONFIGURABLE', reviewed=True,
                rate=D(pct)/100, no_risk_confirmed=points == 0,
                job_days=days, evaluated_pre_fee_revenue=revenue,
                reasoning_internal=str({'answers': answers, 'duration_points': duration_points,
                                        'revenue_points': revenue_points, 'score': points,
                                        'maximum_score': 16, 'rate_percent': pct}),
                answers=dict(answers), score=points)
