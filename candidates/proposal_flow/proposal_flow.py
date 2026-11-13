"""Offline integration reference. Never replaces native approval/source guards.
SQLite is a test adapter, not an authorized production datastore or ACL boundary.
"""
import json, hashlib, sqlite3, html
from decimal import Decimal, InvalidOperation
from collections import defaultdict

class Hold(ValueError): pass

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
def digest(value): return hashlib.sha256(canonical(value).encode()).hexdigest()
def cents(value):
    # Integer-only parser: independent of process-global Decimal precision/traps.
    import re
    if not isinstance(value,str): raise Hold('AMOUNT_MUST_BE_DECIMAL_STRING')
    if len(value)>32 or not re.fullmatch(r'[0-9]+(?:\.[0-9]{1,2})?',value): raise Hold('INVALID_AMOUNT')
    whole,_,fraction=value.partition('.')
    result=int(whole)*100+int((fraction+'00')[:2])
    if result>10000000000: raise Hold('INVALID_AMOUNT')
    return result
def money(value):
    if type(value) is not int or value<0: raise Hold('INVALID_CENTS')
    return f'{value//100}.{value%100:02d}'
def nonempty(value): return isinstance(value,str) and bool(value.strip())

def validate(packet):
    for field in ['deal_id','customer','project','policy_version']:
        if not nonempty(packet.get(field)): raise Hold('MISSING_'+field)
    versions=packet.get('source_versions')
    if not isinstance(versions,dict) or not versions or any(not nonempty(k) or not nonempty(v) for k,v in versions.items()): raise Hold('MISSING_SOURCE_VERSIONS')
    rows=packet.get('scopes')
    if not isinstance(rows,list) or not rows: raise Hold('MISSING_SCOPES')
    seen=set(); types={}; total=0
    for row in rows:
        for field in ['scope_id','flooring_type_id','flooring_type','description']:
            if not nonempty(row.get(field)): raise Hold('MISSING_'+field)
        if row['scope_id'] in seen: raise Hold('DUPLICATE_SCOPE')
        seen.add(row['scope_id'])
        tid=row['flooring_type_id']
        if tid in types and types[tid] != row['flooring_type']: raise Hold('CONFLICTING_TYPE_LABEL')
        types[tid]=row['flooring_type']
        for field in ['inclusions','exclusions']:
            if not isinstance(row.get(field),list) or not row[field] or any(not nonempty(v) for v in row[field]): raise Hold('MISSING_'+field)
        total+=cents(row.get('all_inclusive_amount'))
    if total != cents(packet.get('total')): raise Hold('TOTAL_RECONCILIATION_FAILED')
    if len(types)!=packet.get('flooring_type_count'): raise Hold('TYPE_COUNT_MISMATCH')
    return packet

class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS revisions(estimate TEXT, revision INTEGER, body TEXT, hash TEXT, PRIMARY KEY(estimate,revision));
        CREATE TABLE IF NOT EXISTS heads(estimate TEXT PRIMARY KEY, revision INTEGER);
        CREATE TABLE IF NOT EXISTS requests(key TEXT PRIMARY KEY, fingerprint TEXT, estimate TEXT, revision INTEGER);
        CREATE TABLE IF NOT EXISTS reviews(estimate TEXT, revision INTEGER, hash TEXT, dependencies TEXT, reviewer TEXT, PRIMARY KEY(estimate,revision));
        CREATE TABLE IF NOT EXISTS outbox(artifact_id TEXT PRIMARY KEY, estimate TEXT, revision INTEGER, envelope TEXT, public TEXT, state TEXT);''')
    def load(self,estimate,revision=None):
        if revision is None:
            head=self.db.execute('SELECT revision FROM heads WHERE estimate=?',(estimate,)).fetchone()
            if not head: raise Hold('UNKNOWN_ESTIMATE')
            revision=head[0]
        row=self.db.execute('SELECT body,hash FROM revisions WHERE estimate=? AND revision=?',(estimate,revision)).fetchone()
        if not row: raise Hold('UNKNOWN_REVISION')
        return {'estimate_id':estimate,'revision':revision,'hash':row[1],'packet':json.loads(row[0])}
    def save(self,estimate,expected_revision,packet,request_key):
        validate(packet)
        if not nonempty(estimate) or not nonempty(request_key): raise Hold('INVALID_ID')
        fingerprint=digest([estimate,expected_revision,packet]); body=canonical(packet)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            prior=self.db.execute('SELECT fingerprint,estimate,revision FROM requests WHERE key=?',(request_key,)).fetchone()
            if prior:
                if prior[0]!=fingerprint: raise Hold('IDEMPOTENCY_KEY_REUSED')
                self.db.execute('COMMIT'); return self.load(prior[1],prior[2])
            head=self.db.execute('SELECT revision FROM heads WHERE estimate=?',(estimate,)).fetchone()
            current=head[0] if head else 0
            if current != expected_revision: raise Hold('STALE_WRITE')
            if current and self.load(estimate)['packet']['deal_id'] != packet['deal_id']: raise Hold('IMMUTABLE_DEAL_ID')
            rev=current+1
            self.db.execute('INSERT INTO revisions VALUES(?,?,?,?)',(estimate,rev,body,digest(packet)))
            self.db.execute('INSERT OR REPLACE INTO heads VALUES(?,?)',(estimate,rev))
            self.db.execute('INSERT INTO requests VALUES(?,?,?,?)',(request_key,fingerprint,estimate,rev))
            self.db.execute("UPDATE outbox SET state='cancelled_stale' WHERE estimate=? AND revision<>? AND state='queued'",(estimate,rev))
            self.db.execute('COMMIT'); return self.load(estimate,rev)
        except Exception:
            if self.db.in_transaction: self.db.execute('ROLLBACK')
            raise
    def review(self,estimate,revision,dependencies,reviewer):
        # Serialize the whole check/write against all revision saves.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self._review(estimate,revision,dependencies,reviewer)
            self.db.execute("COMMIT")
        except Exception:
            if self.db.in_transaction: self.db.execute("ROLLBACK")
            raise
    def _review(self,estimate,revision,dependencies,reviewer):
        """Test-only review. Native implementation must resolve trusted identity/receipt itself."""
        if not nonempty(reviewer): raise Hold('MISSING_REVIEWER')
        item=self.load(estimate)
        if item['revision']!=revision: raise Hold('STALE_REVIEW')
        if dependencies != self.dependencies(item['packet']): raise Hold('STALE_DEPENDENCIES')
        self.db.execute('INSERT OR REPLACE INTO reviews VALUES(?,?,?,?,?)',(estimate,revision,item['hash'],canonical(dependencies),reviewer))
    @staticmethod
    def dependencies(packet): return {'sources':packet['source_versions'],'policy':packet['policy_version']}
    def preview(self,estimate,revision,current_dependencies):
        # Linearization point is COMMIT. A later revision may stale this draft;
        # this method is NOT permission to publish it after the transaction.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            result=self._preview(estimate,revision,current_dependencies)
            self.db.execute("COMMIT")
            return result
        except Exception:
            if self.db.in_transaction: self.db.execute("ROLLBACK")
            raise
    def _preview(self,estimate,revision,current_dependencies):
        item=self.load(estimate)
        if item['revision']!=revision: raise Hold('STALE_EXPORT')
        review=self.db.execute('SELECT hash,dependencies FROM reviews WHERE estimate=? AND revision=?',(estimate,revision)).fetchone()
        if not review or review[0]!=item['hash']: raise Hold('NOT_REVIEWED')
        if review[1]!=canonical(current_dependencies) or current_dependencies!=self.dependencies(item['packet']): raise Hold('STALE_DEPENDENCIES')
        p=item['packet']; groups={}
        for row in p['scopes']:
            key=row['flooring_type_id']
            if key not in groups: groups[key]={'flooring_type':row['flooring_type'],'amount_cents':0,'scopes':[]}
            g=groups[key]; g['amount_cents']+=cents(row['all_inclusive_amount'])
            g['scopes'].append({k:row[k] for k in ['description','inclusions','exclusions']})
        lines=[]
        for key in sorted(groups):
            g=groups[key]; g['all_inclusive_amount']=money(g.pop('amount_cents')); lines.append(g)
        # Explicit construction only: never copy a private row/receipt into output.
        return {'status':'LOCAL TEST DRAFT — NOT A CUSTOMER OFFER','release_allowed':False,'customer':p['customer'],'project':p['project'],'currency':'USD','lines':lines,'total':p['total']}

    def _envelope(self,estimate,revision,current_dependencies,public):
        item=self.load(estimate,revision)
        return {'estimate_id':estimate,'revision':revision,'revision_hash':item['hash'],
                'dependencies':current_dependencies,'public_hash':digest(public),
                'format_version':'customer_projection_v1'}
    def enqueue_draft(self,estimate,revision,current_dependencies):
        """Atomic test-only outbox creation. Envelope stays outside customer payload."""
        self.db.execute('BEGIN IMMEDIATE')
        try:
            public=self._preview(estimate,revision,current_dependencies)
            envelope=self._envelope(estimate,revision,current_dependencies,public)
            artifact_id=digest(envelope)
            self.db.execute('INSERT OR IGNORE INTO outbox VALUES(?,?,?,?,?,?)',
                (artifact_id,estimate,revision,canonical(envelope),canonical(public),'queued'))
            row=self.db.execute('SELECT state FROM outbox WHERE artifact_id=?',(artifact_id,)).fetchone()
            self.db.execute('COMMIT')
            return {'artifact_id':artifact_id,'private_envelope':envelope,'state':row[0],
                    'release_allowed':False,'publishable':False}
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
    def dispatch_test(self,artifact_id,current_dependencies):
        """Simulate consumption within the same transaction as freshness validation.
        No external send, callback, public token or publication permission is produced.
        A real asynchronous network send needs a separate production protocol.
        """
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT estimate,revision,envelope,public,state FROM outbox WHERE artifact_id=?',(artifact_id,)).fetchone()
            if not row:raise Hold('UNKNOWN_ARTIFACT')
            estimate,revision,raw_envelope,raw_public,state=row
            if state=='queued':
                try:
                    public=self._preview(estimate,revision,current_dependencies)
                    envelope=self._envelope(estimate,revision,current_dependencies,public)
                    if raw_envelope!=canonical(envelope) or raw_public!=canonical(public) or artifact_id!=digest(envelope):
                        raise Hold('ARTIFACT_INTEGRITY_MISMATCH')
                    state='dispatched_test'
                except Hold:
                    state='cancelled_stale'
                self.db.execute('UPDATE outbox SET state=? WHERE artifact_id=?',(state,artifact_id))
            self.db.execute('COMMIT')
            return {'artifact_id':artifact_id,'state':state,'release_allowed':False,'publishable':False,
                    'external_send_performed':False}
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

def render_html(public,logo_data_uri):
    """Supply verified company logo PNG/JPEG. No remote fetches or hidden private payload."""
    import base64
    if not isinstance(logo_data_uri,str) or not logo_data_uri.startswith(('data:image/png;base64,','data:image/jpeg;base64,')): raise Hold('VERIFIED_LOGO_REQUIRED')
    try: blob=base64.b64decode(logo_data_uri.split(',',1)[1],validate=True)
    except Exception: raise Hold('INVALID_LOGO')
    if not (blob.startswith(b'\x89PNG\r\n\x1a\n') or blob.startswith(b'\xff\xd8')): raise Hold('INVALID_LOGO')
    e=html.escape
    parts=['<!doctype html><html><meta charset="utf-8"><title>Flooring proposal preview</title><style>body{font:16px Arial;max-width:850px;margin:40px auto;color:#18314b}img{max-width:220px;max-height:100px}section{border-top:1px solid #aac;padding:15px 0}small{color:#555}</style>',f'<img alt="Company logo" src="{logo_data_uri}">',f'<p>{e(public["status"])}</p>',f'<h1>{e(public["project"])}</h1><p>Prepared for {e(public["customer"])}</p>']
    for line in public['lines']:
        parts.append(f'<section><h2>{e(line["flooring_type"])}: ${e(line["all_inclusive_amount"])}</h2><p>All-inclusive price for the scope described below.</p>')
        for scope in line['scopes']:
            parts.append(f'<h3>{e(scope["description"])}</h3>')
            for key in ['inclusions','exclusions']:
                parts.append('<strong>'+key.title()+'</strong><ul>'+''.join('<li>'+e(v)+'</li>' for v in scope[key])+'</ul>')
        parts.append('</section>')
    parts.append(f'<p>Work interrupted by other trades, changed site conditions, or changes to the included scope may require a written change order and schedule adjustment.</p><h2>Total: ${e(public["total"])} USD</h2><small>Internal test preview. Not approved for customer delivery.</small></html>')
    return ''.join(parts)
