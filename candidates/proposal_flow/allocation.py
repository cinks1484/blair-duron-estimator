"""Offline, exact-cent allocation seam. No source authentication or release authority.
Expert default: allocate each shared sell component proportionally to explicit,
nonnegative pre-fee baseline cents for eligible flooring types, largest remainders
first and stable type ID as the tie-breaker. Never derive eligibility from labels.
"""
from proposal_flow import Hold, cents, money, nonempty

POLICY='expert_proportional_baseline_largest_remainder_v1'
COMPONENTS={'baseline_sell','project_adjustment','insurance','bond','material_tax'}

def allocate(packet):
    if packet.get('allocation_policy')!=POLICY: raise Hold('UNSUPPORTED_ALLOCATION_POLICY')
    types=packet.get('flooring_types')
    if not isinstance(types,list) or not types: raise Hold('MISSING_FLOORING_TYPES')
    type_map={}
    for row in types:
        if not isinstance(row,dict) or not nonempty(row.get('type_id')) or not nonempty(row.get('label')): raise Hold('INVALID_TYPE')
        key=row['type_id']
        if key in type_map: raise Hold('DUPLICATE_TYPE')
        # A type requires affirmative scope evidence, never an inferred name match.
        if not nonempty(row.get('scope_ref')): raise Hold('UNSPECIFIED_SCOPE')
        type_map[key]=row
    basis=packet.get('reviewed_baseline_by_type')
    if not isinstance(basis,dict) or set(basis)!=set(type_map):raise Hold('MISSING_REVIEWED_BASELINE')
    basis={k:cents(v) for k,v in basis.items()}
    baseline_actual={k:0 for k in type_map}
    expected=packet.get('expected_owner_keys')
    if not isinstance(expected,list) or not expected or any(not nonempty(k) for k in expected) or len(expected)!=len(set(expected)): raise Hold('INVALID_OWNER_MANIFEST')
    rows=packet.get('sell_components')
    if not isinstance(rows,list) or not rows: raise Hold('MISSING_COMPONENTS')
    seen=set();totals={key:0 for key in type_map};trace=[];component_totals={k:0 for k in COMPONENTS}
    for row in rows:
        if not isinstance(row,dict):raise Hold('INVALID_COMPONENT')
        owner=row.get('owner_key')
        if not nonempty(owner) or owner in seen:raise Hold('DUPLICATE_OR_INVALID_OWNER')
        seen.add(owner)
        if not nonempty(row.get('source_ref')) or not nonempty(row.get('source_version')):raise Hold('MISSING_SOURCE_PROVENANCE')
        component=row.get('component')
        if component not in COMPONENTS:raise Hold('INVALID_COMPONENT_BOUNDARY')
        amount=cents(row.get('amount'))
        if amount==0 and not nonempty(row.get('zero_reason')):raise Hold('UNEXPLAINED_ZERO')
        component_totals[component]+=amount
        if row.get('ownership')=='direct':
            key=row.get('type_id')
            if key not in type_map or 'weights' in row:raise Hold('INVALID_DIRECT_OWNER')
            shares={key:amount}
        elif row.get('ownership')=='shared':
            if 'type_id' in row:raise Hold('AMBIGUOUS_OWNER')
            # Material tax follows the actual taxable material owner, not general shared-cost weights.
            if component=='material_tax':raise Hold('MATERIAL_TAX_REQUIRES_DIRECT_OWNER')
            weights=row.get('weights')
            if not isinstance(weights,dict) or not weights or any(k not in type_map for k in weights):raise Hold('INVALID_ELIGIBILITY')
            parsed={k:cents(v) for k,v in weights.items()}
            if any(v!=basis[k] for k,v in parsed.items()):raise Hold('WEIGHT_BASELINE_MISMATCH')
            denominator=sum(parsed.values())
            if not denominator:raise Hold('ZERO_ALLOCATION_BASIS')
            shares={k:(amount*w)//denominator for k,w in parsed.items()}
            remaining=amount-sum(shares.values())
            order=sorted(parsed,key=lambda k:(-(amount*parsed[k]%denominator),k))
            for key in order[:remaining]:shares[key]+=1
        else:raise Hold('UNSPECIFIED_OWNERSHIP')
        if sum(shares.values())!=amount:raise Hold('ALLOCATION_RESIDUAL')
        for key,value in shares.items():
            totals[key]+=value
            if component=='baseline_sell':baseline_actual[key]+=value
        trace.append({'owner_key':owner,'source_ref':row['source_ref'],'source_version':row['source_version'],
                      'component':component,'amount':money(amount),'allocations':{k:money(v) for k,v in sorted(shares.items())}})
    if baseline_actual!=basis:raise Hold('BASELINE_MANIFEST_MISMATCH')
    if seen!=set(expected):raise Hold('INCOMPLETE_OWNER_MANIFEST')
    boundaries=packet.get('pricing_component_totals')
    if not isinstance(boundaries,dict) or set(boundaries)!=COMPONENTS:raise Hold('MISSING_PRICING_BOUNDARIES')
    if any(cents(boundaries[k])!=component_totals[k] for k in COMPONENTS):raise Hold('PRICING_BOUNDARY_MISMATCH')
    total=cents(packet.get('customer_total'))
    if sum(totals.values())!=total:raise Hold('CUSTOMER_TOTAL_MISMATCH')
    return {'release_allowed':False,'policy':POLICY,'customer_total':money(total),
        'type_prices':[{'type_id':k,'flooring_type':type_map[k]['label'],'all_inclusive_amount':money(totals[k])} for k in sorted(totals)],
        'internal_allocation_trace':trace}
