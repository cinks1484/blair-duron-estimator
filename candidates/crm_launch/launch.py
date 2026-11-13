"""Executable mapping contract; not a deployed CRM/Creator adapter."""
import re
from urllib.parse import urlencode
BASE = 'https://creatorapp.zoho.com/blairduron/environment/development/blair-duron-job-lifecycle/'

def deal_id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{10,25}', value):
        raise ValueError('CRM identity must be an unchanged decimal string')
    return value

def launch_url(identity):
    return BASE + '#Form:Estimate?' + urlencode({'CRM_Deal_ID': deal_id(identity)})

def prefill(identity, fetched_deal, *, authorized):
    identity = deal_id(identity)
    if authorized is not True:
        raise PermissionError('Current actor must have access to the specific deal')
    if not isinstance(fetched_deal, dict) or fetched_deal.get('id') != identity:
        raise ValueError('CRM read failed or returned another identity')
    title = fetched_deal.get('Deal_Name')
    if not isinstance(title, str) or not title.strip():
        raise ValueError('Deal name missing')
    result = {'CRM_Deal_ID': identity, 'Estimate_Title': title,
              'Estimate_Status': 'Draft', 'Intake_Purpose': 'Job estimate'}
    job = fetched_deal.get('Job')
    if job is not None:
        if not isinstance(job, dict):
            raise ValueError('Malformed Job lookup')
        result['Job_ID'] = deal_id(job.get('id'))
    # No address in verified Deals schema. Never substitute an account's billing address.
    return result

def validate_binding(saved, submitted, fetched_deal, *, authorized):
    identity = deal_id(submitted.get('CRM_Deal_ID'))
    if saved is not None and saved.get('CRM_Deal_ID') != identity:
        raise ValueError('Existing estimate cannot be rebound to a different deal')
    trusted = prefill(identity, fetched_deal, authorized=authorized)
    if submitted.get('Job_ID', '') != trusted.get('Job_ID', ''):
        raise ValueError('Job link must match the verified deal lookup')
    return trusted
