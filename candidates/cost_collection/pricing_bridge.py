"""Non-releasing cost-to-pricing transport. No invented totals or rounding."""
from decimal import Decimal, Context, localcontext

# Classification only. Never confers a sell rate, tax basis or markup policy.
KIND_MAP = {'material': 'material', 'labor': 'labor', 'equipment': 'equipment',
            'travel': 'travel', 'consumables': 'other', 'freight': 'other',
            'direct_charges': 'other'}

EXACT_PRICING_CONTRACT = 'BD_PRICING_EXACT_COST_R2'

def _pricing_cost_transport(result, target_contract=None):
    exact_target = target_contract == EXACT_PRICING_CONTRACT
    rows, holds = [], list(result.get('holds', []))
    for key, row in sorted(result.get('ledger_by_owner', {}).items()):
        kind = row['category'] if exact_target and row['category'] in KIND_MAP else KIND_MAP.get(row['category'])
        if row['category'] == 'lodging_per_diem' and exact_target:
            kind = 'lodging_per_diem'
        elif row['category'] == 'lodging_per_diem':
            # Cannot split a combined dollar amount without source evidence.
            kind = row.get('pricing_kind')
            if kind not in ('lodging', 'per_diem'):
                holds.append('HOLD_LODGING_PER_DIEM_SPLIT:' + key)
                continue
        if kind is None:
            holds.append('HOLD_PRICING_CATEGORY:' + key)
            continue
        amount = row['unrounded_decimal']
        decimal = Decimal(amount)
        if exact_target and decimal.as_tuple().exponent < -12:
            holds.append('HOLD_PRICING_COST_PRECISION:' + key)
        if not exact_target and decimal != decimal.quantize(Decimal('.01')):
            holds.append('HOLD_PRICING_REQUIRES_APPROVED_ROUNDING_BOUNDARY:' + key)
        entry = {'owner_key': key, 'kind': kind, 'amount': amount,
                 'source_ref': row['source_reference'],
                 'collection_category': row['category'],
                 'source_fingerprint': row['source_fingerprint'],
                 'cost_resource_keys': list(row['cost_resource_keys']),
                 'covers': list(row['covers'])}
        if decimal == 0:
            if not row.get('zero_reason'):
                holds.append('HOLD_ZERO_COST_REASON:' + key)
            else:
                entry['zero_reason'] = row['zero_reason']
        rows.append(entry)
    return {'contract': 'BD_COST_PRICING_TRANSPORT_R2', 'target_contract': target_contract, 'cost_rows': rows,
            'observed_cost_owners': [r['owner_key'] for r in rows],
            # Expected owners must come from a separately verified scope manifest.
            'expected_cost_owners': None, 'cost_complete': False,
            'ownership_complete': False, 'versions_current': False,
            'baseline_rows': None, 'baseline_complete': False,
            'quote_ready': False, 'release_allowed': False, 'records_written': False,
            'estimate_id': result.get('estimate_id'),
            'captured_source_fingerprint': result.get('captured_source_fingerprint'),
            'holds': sorted(set(holds + ['HOLD_INDEPENDENT_EXPECTED_COST_MANIFEST',
                                       'HOLD_COMPLETE_COST_AND_CUSTOMER_BASELINE']))}


def pricing_cost_transport(result, target_contract=None):
    with localcontext(Context(prec=80)):
        return _pricing_cost_transport(result, target_contract)
