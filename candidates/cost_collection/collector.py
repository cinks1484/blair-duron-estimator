"""Pure, read-only cost reconciliation. Never grants financial or workflow release."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, Context, localcontext
import hashlib
import json

CATEGORIES = ('material', 'labor', 'equipment', 'consumables', 'travel',
              'lodging_per_diem', 'freight', 'direct_charges')
ALIASES = {'technician_regular_allowance': 'labor',
           'testing_technician_regular_allowance': 'labor'}

def decimal_amount(value):
    if value is None or isinstance(value, bool):
        raise ValueError('missing or invalid amount')
    try:
        d = Decimal(str(value))
        if not d.is_finite() or d < 0 or d > Decimal('100000000'):
            raise ValueError('nonfinite, negative or out-of-bound amount')
        if d.as_tuple().exponent < -12:
            raise ValueError('unsupported amount precision')
        return d
    except InvalidOperation as e:
        raise ValueError('invalid amount') from e

def money(value):
    try:
        d = Decimal(str(value))
        if not d.is_finite() or d < 0:
            raise ValueError('invalid aggregate amount')
        return d.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    except InvalidOperation as e:
        raise ValueError('unsupported aggregate precision') from e

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()

def _collect(snapshot, additional_rows=(), final_source_fingerprint=None):
    """Reconcile a captured current ledger and explicitly supplied cost candidates.

    Additional rows use the existing owner schema plus estimate_id and
    collection_source_fingerprint. Caller must capture current sources twice.
    Input fingerprints detect drift, not authenticity. No network or writes.
    """
    holds = list(snapshot.get('ledger', {}).get('holds', []))
    source = snapshot.get('current_source_fingerprint')
    estimate = snapshot.get('estimate_id')
    if not source or not estimate:
        holds.append('HOLD_SAVED_SOURCE_IDENTITY')
    if not final_source_fingerprint or final_source_fingerprint != source:
        holds.append('HOLD_SOURCE_RECHECK')
    if snapshot.get('component_review_available') is not True:
        holds.append('HOLD_COMPONENT_CAPTURE')
    baseline = snapshot.get('ledger', {}).get('ledger_by_owner', {})
    rows = []
    for key, row in baseline.items():
        if key != row.get('owner_key'):
            holds.append('HOLD_OWNER_KEY_MISMATCH:' + str(key))
            continue
        rows.append((row, False))
    rows.extend((r, True) for r in additional_rows)
    owners, resources, coverage = {}, {}, {}
    conflicts = set()
    for row, extra in rows:
        key = row.get('owner_key')
        if not isinstance(key, str) or not key:
            holds.append('HOLD_OWNER_IDENTITY')
            continue
        category = ALIASES.get(row.get('category'), row.get('category'))
        if category not in CATEGORIES:
            holds.append('HOLD_CATEGORY:' + key)
            conflicts.add(key)
            continue
        if extra and (row.get('estimate_id') != estimate or
                      row.get('collection_source_fingerprint') != source):
            holds.append('HOLD_CANDIDATE_BINDING:' + key)
            conflicts.add(key)
            continue
        if extra and row.get('scope_id') is not None and row['scope_id'] not in {s.get('scope_id') for s in snapshot.get('source_rows', [])}:
            holds.append('HOLD_CANDIDATE_SCOPE:' + key)
            conflicts.add(key)
            continue
        if not row.get('source_reference') or not row.get('source_fingerprint'):
            holds.append('HOLD_SOURCE_EVIDENCE:' + key)
            conflicts.add(key)
            continue
        keys = row.get('cost_resource_keys')
        covers = row.get('covers', [])
        if not isinstance(keys, list) or not keys or any(not isinstance(k, str) or not k for k in keys) or len(set(keys)) != len(keys):
            holds.append('HOLD_RESOURCE_IDENTITY:' + key)
            conflicts.add(key)
            continue
        if not isinstance(covers, list) or any(not isinstance(k, str) or not k for k in covers):
            holds.append('HOLD_COVERAGE_IDENTITY:' + key)
            conflicts.add(key)
            continue
        try:
            if extra and isinstance(row.get('cost'), float):
                raise ValueError('candidate costs require decimal strings')
            cost = decimal_amount(row.get('cost'))
        except ValueError:
            holds.append('HOLD_COST:' + key)
            conflicts.add(key)
            continue
        canonical = dict(row, category=category, cost=str(cost), unrounded_decimal=str(cost), covers=list(covers))
        if key in owners:
            if owners[key] != canonical:
                conflicts.add(key)
                holds.append('HOLD_OWNER_CONFLICT:' + key)
            continue  # exact repeat is non-additive
        owners[key] = canonical
        for kind, index, identifiers in [('RESOURCE', resources, keys), ('COVERAGE', coverage, covers)]:
            for identifier in identifiers:
                if identifier in index and index[identifier] != key:
                    conflicts.update((key, index[identifier]))
                    holds.append('HOLD_DUPLICATE_' + kind + ':' + identifier)
                else:
                    index[identifier] = key
    accepted = {k: v for k, v in owners.items() if k not in conflicts}
    categories = {}
    for category in CATEGORIES:
        members = [v for v in accepted.values() if v['category'] == category]
        categories[category] = {
            'status': 'PARTIAL_KNOWN' if members else 'HELD_UNKNOWN',
            'known_cost': str(money(sum((decimal_amount(v['cost']) for v in members), Decimal('0')))) if members else None,
            'known_cost_unrounded': str(sum((decimal_amount(v['cost']) for v in members), Decimal('0'))) if members else None,
            'complete_cost': None,
            'owner_keys': sorted(v['owner_key'] for v in members),
        }
        holds.append('HOLD_CATEGORY_COMPLETENESS:' + category)
    for ob in snapshot.get('obligations', []):
        if ob.get('disposition') in ('OWNED', 'INCLUDED') and ob.get('need_cost'):
            owner = accepted.get(ob.get('owner_key'))
            if owner is None or ob.get('key') not in owner['covers']:
                holds.append('HOLD_OBLIGATION_OWNER:' + str(ob.get('key')))
        elif ob.get('disposition') == 'EXCLUDED':
            if not ob.get('decision_fingerprint') or not ob.get('reason'):
                holds.append('HOLD_EXCLUSION_EVIDENCE:' + str(ob.get('key')))
        elif ob.get('disposition') not in ('OWNED', 'INCLUDED'):
            holds.append('HOLD_OBLIGATION:' + str(ob.get('key')))
    baseline_sum = sum((decimal_amount(r['cost']) for k, r in accepted.items() if k in baseline), Decimal('0'))
    try:
        if money(baseline_sum) != money(snapshot.get('ledger', {}).get('known_cost_subtotal')):
            holds.append('HOLD_BASELINE_SUBTOTAL_RECONCILIATION')
    except ValueError:
        holds.append('HOLD_BASELINE_SUBTOTAL_RECONCILIATION')
    return {
        'contract': 'BD_COST_COLLECTION_DRY_RUN_R2', 'status': 'HOLD_COMPLETE_COST',
        'estimate_id': estimate, 'captured_source_fingerprint': source,
        'source_recheck_matches': bool(source and source == final_source_fingerprint),
        'categories': categories, 'ledger_by_owner': accepted,
        'rejected_owner_keys': sorted(conflicts),
        'known_cost_subtotal': str(money(sum((decimal_amount(r['cost']) for r in accepted.values()), Decimal('0')))) if accepted else None,
        'known_cost_subtotal_unrounded': str(sum((decimal_amount(r['cost']) for r in accepted.values()), Decimal('0'))) if accepted else None,
        'rounding_policy': 'EXACT_OWNER_COSTS_AGGREGATE_HALF_UP_DISPLAY_ONLY',
        'complete_estimated_cost': None, 'actual_cost_total': None,
        'final_selling_total': None, 'tax_inclusive_total': None,
        'quote_ready': False, 'approval_granted': False, 'release_allowed': False,
        'records_written': False, 'live_verified': False,
        'holds': sorted(set(holds)),
    }

def collect(snapshot, additional_rows=(), final_source_fingerprint=None):
    # Fixed context resets caller precision/traps; all accepted sums remain exact.
    with localcontext(Context(prec=80)):
        if len(snapshot.get('ledger', {}).get('ledger_by_owner', {})) + len(additional_rows) > 1000:
            limited = dict(snapshot)
            limited['ledger'] = dict(snapshot.get('ledger', {}), ledger_by_owner={},
                known_cost_subtotal=None, holds=list(snapshot.get('ledger', {}).get('holds', [])) + ['HOLD_OWNER_ROW_LIMIT'])
            return _collect(limited, (), final_source_fingerprint)
        return _collect(snapshot, additional_rows, final_source_fingerprint)

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('snapshot')
    p.add_argument('--candidates')
    p.add_argument('--final-source-fingerprint')
    args = p.parse_args()
    with open(args.snapshot) as f:
        snapshot = json.load(f)
    additions = []
    if args.candidates:
        with open(args.candidates) as f:
            additions = json.load(f)
    print(json.dumps(collect(snapshot, additions, args.final_source_fingerprint), indent=2))
