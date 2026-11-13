"""Synthetic cross-package smoke tests, not a native adapter or signoff.

Run from this directory: python -B -m unittest -v
All data and review assertions are invented. No network, real CRM or native writes.
The interview check executes only the candidate's GC conflict expression translated
to Python; it does not execute the whole Deluge function. Staffing is the repository's
superseded active-hour reference. JSON and SQLite are local test persistence only.
"""
import ast
import copy
import json
from decimal import Decimal as D, ROUND_HALF_UP
from fractions import Fraction as F
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
for directory in ('crm_launch', 'labor_staffing', 'cost_collection', 'pricing', 'proposal_flow'):
    sys.path.insert(0, str(ROOT / 'candidates' / directory))
sys.path.insert(0, str(ROOT / 'release'))
from launch import prefill, validate_binding
from staffing_bridge import plan, management_cost
from collector import collect, fingerprint, CATEGORIES
from pricing_bridge import pricing_cost_transport, EXACT_PRICING_CONTRACT
from pricing_rules import calculate, assess_risk
from allocation import allocate, POLICY
from proposal_flow import Store, Hold, cents, money, render_html
from release_controls import release_ready, REQUIRED_GATES

FIXTURE = Path(__file__).with_name('fixture.json')


def fixture():
    return json.loads(FIXTURE.read_text())


def gc_conflict(prior_days, prior_basis, days, basis):
    """Source-tied expression check ONLY. This is not a Deluge interpreter."""
    source = (ROOT / 'candidates/interview_gc_conflict/flooring_intake_readiness_r1.candidate.deluge').read_text()
    line = next(line.strip() for line in source.splitlines()
                if line.strip().startswith('if(g.get("installation_days") != null'))
    expression = line[3:-1]
    for old, new in (
        ('g.get("installation_days").toDecimal()', 'prior_days'),
        ('g.get("installation_days")', 'prior_days'),
        ('g.get("day_basis")', 'prior_basis'), ('null', 'None'),
        ('&&', ' and '), ('||', ' or ')):
        expression = expression.replace(old, new)
    tree = ast.parse(expression, mode='eval')
    allowed = (ast.Expression, ast.BoolOp, ast.Compare, ast.Name, ast.Load,
               ast.Constant, ast.And, ast.Or, ast.NotEq)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise AssertionError('Unexpected candidate expression; re-review required')
    return eval(compile(tree, '<source-tied-expression-only>', 'eval'),
                {'__builtins__': {}}, dict(prior_days=prior_days, prior_basis=prior_basis,
                                         days=days, basis=basis))


def fixture_interview_groups(f):
    """Minimal explicit test wiring, NOT an implementation of native readiness."""
    interview = f['interview']
    if interview['contract'] != 'BD_FLOORING_INTAKE_INPUT_R1':
        raise AssertionError('fixture contract')
    groups = {}
    for row in interview['scope_rows']:
        if row['gc_known'] != 'Yes' or row['gc_day_basis'] != 'Working days' or not row['gc_source']:
            raise AssertionError('fixture requires confirmed working production days')
        if row['unit'] != 'SF' or D(row['quantity']) <= 0 or D(row['gc_days']) <= 0:
            raise AssertionError('fixture quantity/unit/window')
        key = row['type_id']
        previous = groups.get(key)
        if gc_conflict(D(previous['days']) if previous else None,
                       previous['basis'] if previous else '', D(row['gc_days']), row['gc_day_basis']):
            raise AssertionError('interview GC conflict')
        if previous is None:
            groups[key] = dict(quantity=D(0), days=row['gc_days'], basis=row['gc_day_basis'],
                               label=row['material_name'], unit=row['unit'], scope_ids=[])
        group = groups[key]
        if group['label'] != row['material_name']:
            raise AssertionError('fixture type identity')
        group['quantity'] += D(row['quantity'])
        group['scope_ids'].append(row['scope_id'])
    if len(groups) != interview['declared_type_count']:
        raise AssertionError('fixture declared flooring type count')
    return groups


def prepare(f):
    deal = f['crm_deal']
    identity = deal['id']
    crm = prefill(identity, deal, authorized=True)
    validate_binding(None, crm, deal, authorized=True)
    groups = fixture_interview_groups(f)
    plans = {}
    for key, group in groups.items():
        job = dict(f['schedule_fixture'], quantity=str(group['quantity']), unit=group['unit'],
                   gc_window_known=True, gc_production_days=group['days'])
        plans[key] = plan(f['production'][key], job)
        if plans[key]['status'] != 'qualified_field_preview':
            raise AssertionError(plans[key]['holds'])
    # This parallel schedule is an explicit synthetic fixture, never inferred for real jobs.
    if set(f['schedule_fixture']['parallel_types']) != set(plans):
        raise AssertionError('fixture schedule coverage')
    return crm, groups, plans


def collected_at(f, plans, revenue, directory):
    rows = copy.deepcopy(f['fixed_costs'])
    for key, p in plans.items():
        for role, hours in p['role_hours'].items():
            rows.append(dict(owner_key=f'labor:{key}:{role}', category='labor',
                             cost=str(D(hours) * D(p['rates'][role])), type_id=key))
    m = management_cost(revenue, f['schedule_fixture']['deduplicated_project_active_hours'],
                        revenue_basis_resolved=True, assistant_superintendent_fraction='0',
                        superintendent_fraction='0')
    rows.append(dict(owner_key='labor:management', category='labor',
                     cost=m['known_straight_time_cost']))
    for row in rows:
        key = row['owner_key']
        row.update(source_reference='SYNTHETIC source ' + key,
                   source_fingerprint='SYNTHETIC source version v1',
                   cost_resource_keys=['SYNTHETIC resource ' + key],
                   covers=['SYNTHETIC obligation ' + key])
    capture = fingerprint({'rows': rows, 'revenue': str(revenue), 'fixture': f})
    snapshot = dict(estimate_id=f['estimate_id'], current_source_fingerprint=capture,
                    component_review_available=True,
                    source_rows=copy.deepcopy(f['interview']['scope_rows']),
                    obligations=[dict(key=row['covers'][0], disposition='OWNED', need_cost=True,
                                      owner_key=row['owner_key']) for row in rows],
                    ledger=dict(holds=[], ledger_by_owner={r['owner_key']:r for r in rows},
                                known_cost_subtotal=str(sum((D(r['cost']) for r in rows), D(0)))))
    # Reopen decimal strings from disk before collection. This is NOT native saved-record proof.
    path = Path(directory) / 'synthetic-cost-snapshot.json'
    path.write_text(json.dumps(snapshot, sort_keys=True))
    reopened = json.loads(path.read_text())
    if reopened != snapshot:
        raise AssertionError('synthetic persistence changed source values')
    collection = collect(reopened, final_source_fingerprint=capture)
    transport = pricing_cost_transport(collection, target_contract=EXACT_PRICING_CONTRACT)
    return snapshot, collection, transport, m


def synthetic_pricing_input(f, transport, revenue):
    """Separate arithmetic experiment; NEVER certifies or modifies collection holds.

    The complete manifests below are independently declared in fixture.json. This
    hard-coded synthetic admission exists only to exercise the pricing seam. A real
    native source binder, permissions, review and completeness proof are absent.
    """
    if f['estimate_id'] != 'SYNTHETIC-INTEGRATION-ONLY':
        raise AssertionError('synthetic fixture only')
    expected_holds = {'HOLD_CATEGORY_COMPLETENESS:' + c for c in CATEGORIES} | {
        'HOLD_INDEPENDENT_EXPECTED_COST_MANIFEST', 'HOLD_COMPLETE_COST_AND_CUSTOMER_BASELINE'}
    if set(transport['holds']) != expected_holds:
        raise AssertionError('additional unresolved source/ownership/precision hold: ' + str(transport['holds']))
    if set(transport['observed_cost_owners']) != set(f['expected_cost_owners']):
        raise AssertionError('independent synthetic cost manifest differs')
    risk = assess_risk(f['risk_answers'], job_days=f['schedule_fixture']['job_days'],
                       pre_fee_revenue=str(revenue), assessment_ref='SYNTHETIC risk')
    return dict(receipt_ref='SYNTHETIC arithmetic fixture, NOT source authentication',
                policy_ref='SYNTHETIC offline reference policies',
                cost_complete=True, ownership_complete=True, versions_current=True,
                baseline_complete=True, cost_rows=copy.deepcopy(transport['cost_rows']),
                expected_cost_owners=copy.deepcopy(f['expected_cost_owners']),
                baseline_rows=copy.deepcopy(f['baseline_rows']),
                expected_baseline_owners=copy.deepcopy(f['expected_baseline_owners']),
                risk=risk, staffing_evaluated_pre_fee_revenue=str(revenue),
                reviewed_bond_cost_scenario=False, tax_state='default')


def run_arithmetic(f, directory):
    crm, groups, plans = prepare(f)
    revenue = D('9000.00')
    seen = set()
    history = []
    for iteration in range(32):
        if revenue in seen:
            raise AssertionError('synthetic solver cycle; no final price')
        seen.add(revenue)
        snapshot, collection, transport, management = collected_at(f, plans, revenue, directory)
        result = calculate(synthetic_pricing_input(f, transport, revenue))
        history.append({'input': str(revenue), 'status': result['status'],
                        'next': str(result.get('next_pre_fee_revenue', revenue))})
        if result['arithmetic_available']:
            return dict(crm=crm, groups=groups, plans=plans, snapshot=snapshot, collection=collection,
                        transport=transport, management=management, pricing=result, iterations=history)
        if result['status'] != 'REPRICE_REQUIRED':
            raise AssertionError(result['holds'])
        if result['customer_total_with_material_tax'] is not None:
            raise AssertionError('nonconverged result exposed a final total')
        revenue = result['next_pre_fee_revenue']
    raise AssertionError('synthetic solver did not converge; no final price')


def allocation_packet(f, result):
    p = result['pricing']
    boundaries = dict(baseline_sell=p['baseline_pre_fee_sell'],
                      project_adjustment=p['project_margin_adjustment'],
                      insurance=p['insurance_customer_charge'], bond=p['bond_customer_charge'],
                      material_tax=p['material_tax_customer_charge'])
    rows = []
    for baseline in f['baseline_rows']:
        amount = D(baseline['amount'])
        if baseline['kind'] == 'material_purchase':
            amount = (amount * D('1.15')).quantize(D('.01'), rounding=ROUND_HALF_UP)
        rows.append(dict(owner_key=baseline['owner_key'], component='baseline_sell',
                         amount=str(amount), ownership='direct', type_id=baseline['type_id']))
    for component in ('project_adjustment', 'insurance', 'bond'):
        rows.append(dict(owner_key='shared:' + component, component=component,
                         amount=str(boundaries[component]), ownership='shared',
                         weights=copy.deepcopy(f['reviewed_baseline_by_type']),
                         zero_reason='SYNTHETIC below bond threshold'))
    for key, amount in f['direct_material_tax_by_type'].items():
        rows.append(dict(owner_key='tax:' + key, component='material_tax', amount=amount,
                         ownership='direct', type_id=key))
    for row in rows:
        row.update(source_ref='SYNTHETIC sell owner ' + row['owner_key'], source_version='fixture-v1')
    # Independent from observed rows, like the cost and baseline fixture manifests.
    owners = f['expected_baseline_owners'] + ['shared:project_adjustment', 'shared:insurance',
              'shared:bond', 'tax:lvt', 'tax:epoxy']
    return dict(allocation_policy=POLICY, flooring_types=[dict(type_id=key, label=group['label'],
                scope_ref='SYNTHETIC scopes ' + ','.join(group['scope_ids']))
                for key, group in result['groups'].items()], sell_components=rows,
                reviewed_baseline_by_type=copy.deepcopy(f['reviewed_baseline_by_type']),
                expected_owner_keys=owners, pricing_component_totals={k:str(v) for k,v in boundaries.items()},
                customer_total=str(p['customer_total_with_material_tax']))


def proposal_packet(f, result):
    allocated = allocate(allocation_packet(f, result))
    scopes = []
    # Two type aggregates retain every area description. No new per-area price policy.
    for row in allocated['type_prices']:
        group = result['groups'][row['type_id']]
        scopes.append(dict(scope_id='type-aggregate:' + row['type_id'],
            flooring_type_id=row['type_id'], flooring_type=row['flooring_type'],
            description='Synthetic installation areas ' + ', '.join(group['scope_ids']),
            inclusions=['Synthetic specified installation'], exclusions=['Unspecified additional work'],
            all_inclusive_amount=row['all_inclusive_amount']))
    return dict(deal_id=result['crm']['CRM_Deal_ID'], customer='Synthetic customer',
                project=result['crm']['Estimate_Title'], policy_version='SYNTHETIC policies v1',
                source_versions={'capture': result['snapshot']['current_source_fingerprint'],
                                 'interview': 'fixture-v1', 'production': 'fixture-v1'},
                flooring_type_count=f['interview']['declared_type_count'],
                total=allocated['customer_total'], scopes=scopes,
                internal_allocation_trace=allocated['internal_allocation_trace'],
                private_cost_snapshot=result['snapshot'],
                private_marker='PRIVATE-INTEGRATION-CANARY-DO-NOT-EXPORT')


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.f = fixture()
        cls.result = run_arithmetic(cls.f, cls.tmp.name)
        cls.packet = proposal_packet(cls.f, cls.result)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def store(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        store = Store(str(Path(tmp.name) / 'fixture.sqlite'))
        self.addCleanup(store.db.close)
        return store

    def saved(self, store):
        item = store.save(self.f['estimate_id'], 0, self.packet, 'synthetic-save-1')
        store.review(self.f['estimate_id'], 1, store.dependencies(self.packet), 'SYNTHETIC reviewer')
        return item

    def test_01_crm_identity_to_persisted_proposal(self):
        store = self.store(); self.saved(store)
        reopened = store.load(self.f['estimate_id'])
        self.assertEqual(reopened['packet']['deal_id'], self.f['crm_deal']['id'])
        self.assertEqual(self.result['crm']['Job_ID'], self.f['crm_deal']['Job']['id'])
        self.assertNotIn('Billing_Street', self.result['crm'])

    def test_02_three_areas_two_types_staffing_and_deduplication(self):
        self.assertEqual(len(self.f['interview']['scope_rows']), 3)
        self.assertEqual(len(self.result['plans']), 2)
        self.assertEqual(self.result['plans']['lvt']['technician_count'], 3)
        self.assertEqual(self.result['plans']['epoxy']['technician_count'], 2)
        self.assertEqual(self.result['plans']['lvt']['foreman_count'], 1)
        self.assertEqual(self.result['plans']['epoxy']['foreman_count'], 1)
        self.assertEqual(D(self.result['plans']['lvt']['active_field_hours']), D(16))
        self.assertEqual(D(self.result['plans']['epoxy']['active_field_hours']), D(16))
        self.assertEqual(sum(k == 'labor:management' for k in self.result['collection']['ledger_by_owner']), 1)

    def test_03_independent_rational_fixed_point_and_total(self):
        # No production Decimal calculation or pricing helper used for this oracle.
        b = F(self.f['expected']['base_excluding_management'])
        a = F(self.f['expected']['management_revenue_coefficient'])
        factor = F(103, 65)
        lower = b * factor / (1 - a * factor)
        upper = (b * factor + F(1, 100)) / (1 - a * factor)
        first = -(-(lower * 100).numerator // (lower * 100).denominator)
        last_exclusive = -(-(upper * 100).numerator // (upper * 100).denominator)
        candidates = list(range(first, last_exclusive))
        self.assertEqual(candidates, [1685508], 'fixture must have exactly one cent fixed point')
        self.assertEqual(self.result['pricing']['selected_pre_fee_sell'], D('16855.08'))
        self.assertGreater(len(self.result['iterations']), 1)
        self.assertEqual(F(self.result['pricing']['complete_estimated_cost']),
                         (b + a * F(1685508, 100)) * F(103, 100))
        self.assertEqual(self.result['pricing']['customer_total_with_material_tax'], D('17443.21'))
        self.assertEqual(self.result['pricing']['reconciliation_residual'], 0)

    def test_04_exact_costs_survive_collection_and_pricing(self):
        collection = self.result['collection']
        self.assertEqual(collection['ledger_by_owner']['freight:project']['cost'], '70.005')
        self.assertEqual(collection['ledger_by_owner']['consumables:project']['cost'], '100.004')
        exact = sum((D(row['amount']) for row in self.result['transport']['cost_rows']), D(0))
        self.assertEqual(exact, self.result['pricing']['pre_allowance_cost'])
        self.assertEqual(set(self.result['transport']['observed_cost_owners']), set(self.f['expected_cost_owners']))

    def test_05_held_transport_is_not_self_certified(self):
        transport = self.result['transport']
        self.assertFalse(transport['cost_complete']); self.assertIsNone(transport['expected_cost_owners'])
        self.assertEqual(calculate(transport)['status'], 'HOLD')
        self.assertIsNone(calculate(transport)['customer_total_with_material_tax'])
        for part in (transport, self.result['collection'], self.result['pricing']):
            self.assertFalse(part['release_allowed'])

    def test_06_pricing_allocation_persistence_projection_and_render(self):
        store = self.store(); self.saved(store)
        public = store.preview(self.f['estimate_id'], 1, store.dependencies(self.packet))
        self.assertEqual(public['total'], self.f['expected']['customer_total'])
        self.assertEqual(sum(cents(row['all_inclusive_amount']) for row in public['lines']), 1744321)
        self.assertEqual(len(public['lines']), 2)
        # Independent integer-cents oracle: baseline + largest-remainder
        # adjustment + insurance + direct material tax (no shared tax).
        self.assertEqual([r['all_inclusive_amount'] for r in public['lines']],
                         [money(342500 + 298929 + 16036 + 4169),
                          money(557500 + 486579 + 26102 + 12506)])
        # Real 1x1 PNG for parser smoke only. Not the company logo or visual approval.
        logo = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aP1sAAAAASUVORK5CYII='
        rendered = render_html(public, logo)
        serialized = json.dumps(public) + rendered
        for forbidden in ('PRIVATE-INTEGRATION-CANARY', 'private_cost_snapshot', 'internal_allocation_trace',
                          'source_fingerprint', 'labor:management', 'technician', self.f['crm_deal']['id']):
            self.assertNotIn(forbidden, serialized)
        for area in ('lvt-a', 'lvt-b', 'epoxy-a'):
            self.assertIn(area, serialized)
        self.assertIn('17443.21', rendered)
        self.assertFalse(public['release_allowed'])

    def test_07_reopen_database_and_idempotent_save_dispatch(self):
        store = self.store(); first = self.saved(store)
        self.assertEqual(store.save(self.f['estimate_id'], 0, self.packet, 'synthetic-save-1'), first)
        dependencies = store.dependencies(self.packet)
        queued = store.enqueue_draft(self.f['estimate_id'], 1, dependencies)
        repeated = store.enqueue_draft(self.f['estimate_id'], 1, dependencies)
        self.assertEqual(queued, repeated)
        path = store.db.execute('PRAGMA database_list').fetchone()[2]
        second = Store(path); self.addCleanup(second.db.close)
        self.assertEqual(second.load(self.f['estimate_id']), first)
        sent = second.dispatch_test(queued['artifact_id'], dependencies)
        self.assertEqual(sent['state'], 'dispatched_test')
        self.assertFalse(sent['external_send_performed'])
        self.assertEqual(second.dispatch_test(queued['artifact_id'], dependencies), sent)

    def test_08_upstream_source_change_invalidates_outbox(self):
        store = self.store(); self.saved(store)
        dependencies = store.dependencies(self.packet)
        queued = store.enqueue_draft(self.f['estimate_id'], 1, dependencies)
        changed = copy.deepcopy(dependencies); changed['sources']['production'] = 'fixture-v2'
        outcome = store.dispatch_test(queued['artifact_id'], changed)
        self.assertEqual(outcome['state'], 'cancelled_stale')
        self.assertFalse(outcome['external_send_performed'])

    def test_09_changed_costs_new_revision_cancel_prior_artifact(self):
        store = self.store(); first = self.saved(store)
        queued = store.enqueue_draft(self.f['estimate_id'], 1, store.dependencies(self.packet))
        f = fixture(); f['fixed_costs'][-1]['cost'] = '51.00'
        with tempfile.TemporaryDirectory() as directory:
            changed = proposal_packet(f, run_arithmetic(f, directory))
        self.assertNotEqual(changed['total'], self.packet['total'])
        self.assertNotEqual(changed['source_versions']['capture'], self.packet['source_versions']['capture'])
        store.save(self.f['estimate_id'], 1, changed, 'synthetic-save-2')
        self.assertEqual(store.load(self.f['estimate_id'], 1), first)
        with self.assertRaisesRegex(Hold, 'NOT_REVIEWED'):
            store.preview(self.f['estimate_id'], 2, store.dependencies(changed))
        self.assertEqual(store.dispatch_test(queued['artifact_id'], store.dependencies(changed))['state'], 'cancelled_stale')

    def test_10_crm_access_and_rebinding_stay_blocked(self):
        deal = self.f['crm_deal']
        with self.assertRaises(PermissionError): prefill(deal['id'], deal, authorized=False)
        wrong = dict(deal, id='3333333333333333333')
        with self.assertRaises(ValueError): prefill(deal['id'], wrong, authorized=True)
        store = self.store(); self.saved(store)
        changed = dict(self.packet, deal_id=wrong['id'])
        with self.assertRaisesRegex(Hold, 'IMMUTABLE_DEAL_ID'):
            store.save(self.f['estimate_id'], 1, changed, 'synthetic-rebind')

    def test_11_conflicting_interview_stops_before_costing(self):
        f = fixture(); f['interview']['scope_rows'][1]['gc_days'] = '3'
        with self.assertRaisesRegex(AssertionError, 'interview GC conflict'): prepare(f)
        f = fixture(); f['interview']['declared_type_count'] = 3
        with self.assertRaisesRegex(AssertionError, 'declared flooring type count'): prepare(f)

    def test_12_missing_cost_or_stale_capture_cannot_enter_synthetic_pricing(self):
        snapshot = copy.deepcopy(self.result['snapshot'])
        snapshot['ledger']['ledger_by_owner'].pop('freight:project')
        transport = pricing_cost_transport(collect(snapshot, final_source_fingerprint=snapshot['current_source_fingerprint']),
                                           target_contract=EXACT_PRICING_CONTRACT)
        with self.assertRaises(AssertionError): synthetic_pricing_input(self.f, transport, D('16855.08'))
        transport = pricing_cost_transport(collect(self.result['snapshot'], final_source_fingerprint='changed'),
                                           target_contract=EXACT_PRICING_CONTRACT)
        self.assertIn('HOLD_SOURCE_RECHECK', transport['holds'])
        with self.assertRaises(AssertionError): synthetic_pricing_input(self.f, transport, D('16855.08'))

    def test_13_repeating_staffing_decimal_is_held_not_rounded(self):
        f = fixture(); f['interview']['scope_rows'][2]['quantity'] = '200'
        _, _, plans = prepare(f)
        self.assertEqual(plans['epoxy']['technician_count'], 3)
        with tempfile.TemporaryDirectory() as directory:
            _, collection, transport, _ = collected_at(f, plans, D('16855.08'), directory)
        self.assertIn('HOLD_COST:labor:epoxy:foreman', collection['holds'])
        self.assertIn('labor:epoxy:foreman', collection['rejected_owner_keys'])
        with self.assertRaises(AssertionError): synthetic_pricing_input(f, transport, D('16855.08'))

    def test_14_allocation_mismatch_blocks_save_input(self):
        packet = allocation_packet(self.f, self.result)
        packet['sell_components'][0]['amount'] = '1725.01'
        with self.assertRaises(Hold): allocate(packet)

    def test_15_offline_green_cannot_satisfy_release(self):
        sha = 'a' * 64
        evidence = {gate:dict(status='PASS', build_sha256=sha, environment='offline',
                             evidence_ref='synthetic-only', tested_at_utc='2026-11-13T00:00:00Z')
                    for gate in REQUIRED_GATES}
        self.assertFalse(release_ready(evidence, sha))


if __name__ == '__main__':
    unittest.main(verbosity=2)
