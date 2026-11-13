"""Pure reference bridge. No writes, no production rate defaults, no release authority."""
from decimal import Decimal, ROUND_CEILING

VERSION = 'labor-staffing-20261113-r1'
BASE_RATES = dict(technician=58, foreman=65, assistant_superintendent=71,
                  superintendent=86, project_engineer=69, project_manager=84)

def number(v):
    if v is None or isinstance(v, bool): raise ValueError('number_required')
    n = Decimal(str(v))
    if not n.is_finite(): raise ValueError('finite_number_required')
    return n

def ceiling(v): return int(v.to_integral_value(rounding=ROUND_CEILING))
def management_fractions(revenue):
    """Nov 7 explicit linear rules. Caller must resolve revenue basis separately."""
    r = number(revenue)
    if r < 0: raise ValueError('negative_revenue')
    return {'project_engineer': min(r/100000, Decimal(1)),
            'project_manager': min(max((r-100000)/400000, Decimal(0)), Decimal(1))}

def burdened_rates():
    return {role: str(Decimal(rate)*Decimal('1.10')) for role,rate in BASE_RATES.items()}

def plan(source, job):
    """Trusted adapter supplies reviewed source and immutable policy, not client flags.

    Source requires *technician* hours per quantity unit; old mixed-person source
    must be explicitly resolved upstream, never relabeled here. Capacity means
    reviewed simultaneous technician limit across verified independent workfronts.
    No foreman production credit is assumed. Hours are active, not paid calendar.
    """
    out = dict(version=VERSION, status='held', holds=[], final_quote_ready=False,
               final_schedule_ready=False, tech_hours=None, crew_count=None,
               technician_count=None, foreman_count=None, active_field_hours=None,
               role_hours={}, straight_time_cost_preview=None, source_ref=source.get('reference'),
               rates=burdened_rates(), release_holds=['Live adapter and permissions not verified',
               'Dated payroll/OT/travel allocation not supplied',
               'Cure, dependencies and calendar finish not calculated'])
    def hold(reason):
        out['holds'].append(reason)
        return out
    if source.get('qualified') is not True or not source.get('reference') or not source.get('version'):
        return hold('qualified_versioned_production_source_required')
    if source.get('hours_basis') != 'technician_hours':
        return hold('mixed_person_or_helper_hours_require_role_resolution')
    if job.get('unit') != source.get('unit'): return hold('source_unit_mismatch')
    if job.get('crew_override') is not None: return hold('estimator_crew_override_not_permitted')
    try:
        q=number(job.get('quantity')); rate=number(source.get('tech_hours_per_unit'))
        lo=number(source.get('min_quantity')); hi=number(source.get('max_quantity'))
        capacity=number(source.get('max_parallel_technicians')); minimum=number(source.get('min_technicians'))
        daily=number(job.get('net_active_hours_per_day'))
        if q<=0 or rate<=0 or not lo<=q<=hi: return hold('quantity_or_production_outside_source_envelope')
        if daily<=0 or daily>24 or capacity<minimum or minimum<1 or capacity!=ceiling(capacity) or minimum!=ceiling(minimum):
            return hold('invalid_source_capacity_or_workday')
    except (ValueError, ArithmeticError): return hold('required_numeric_input_invalid')
    out['tech_hours']=str(q*rate)
    if job.get('site_capacity_reviewed') is not True or not job.get('site_capacity_reference'):
        return hold('job_specific_workfront_and_equipment_capacity_required')
    known=job.get('gc_window_known')
    if known is True:
        try:
            days=number(job.get('gc_production_days'))
            if days<=0: return hold('positive_gc_production_days_required')
        except (ValueError,ArithmeticError): return hold('positive_gc_production_days_required')
        if job.get('gc_window_excludes_cure_and_access_blocks') is not True:
            return hold('gc_window_must_resolve_cure_and_access_blocks')
        count=max(int(minimum),ceiling(q*rate/(daily*days)))
    elif known is False:
        # Fastest arithmetic within specifically reviewed capacity; no universal
        # industry optimum claim, or invented additional workfronts.
        count=int(capacity)
    else: return hold('gc_window_yes_no_required')
    if count>capacity: return hold('required_technicians_exceed_verified_capacity')
    crews=(count+4)//5
    elapsed=q*rate/count
    out.update(technician_count=count,foreman_count=crews,crew_count=crews,
               active_field_hours=str(elapsed),active_day_equivalents=str(elapsed/daily))
    hours={'technician':q*rate,'foreman':elapsed*crews}
    # Management consumes elapsed job time, not summed technician hours. Multi-
    # scope callers must pass deduplicated project duration to separate costing.
    out['role_hours']={k:str(v) for k,v in hours.items()}
    out['status']='qualified_field_preview'
    return out

def management_cost(revenue, elapsed_project_hours, *, revenue_basis_resolved=False,
                    assistant_superintendent_fraction=None, superintendent_fraction=None):
    """Separate project-level call prevents management duplication across scopes.
    No defaults for unresolved superintendent/assistant-superintendent coverage.
    All cost results are straight-time previews; do not stack historical burden.
    """
    holds=[]
    if not revenue_basis_resolved: holds.append('revenue_basis_unresolved')
    f=management_fractions(revenue)
    h=number(elapsed_project_hours)
    if h<0: raise ValueError('negative_duration')
    for role,value in [('assistant_superintendent',assistant_superintendent_fraction),('superintendent',superintendent_fraction)]:
        if value is None: holds.append(role+'_coverage_unresolved')
        else:
            v=number(value)
            if not 0<=v<=1: raise ValueError('invalid_management_fraction')
            f[role]=v
    hours={role:h*value for role,value in f.items()}
    cost=sum(hours[k]*Decimal(BASE_RATES[k])*Decimal('1.10') for k in hours)
    return dict(status='held' if holds else 'straight_time_preview',holds=holds,
                fractions={k:str(v) for k,v in f.items()},role_hours={k:str(v) for k,v in hours.items()},
                known_straight_time_cost=str(cost),complete_cost=None if holds else str(cost),
                final_quote_ready=False)
