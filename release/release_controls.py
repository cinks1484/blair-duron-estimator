"""Offline release acceptance helpers. Not an installed Zoho permission boundary."""
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_GATES = frozenset({'native_compile', 'saved_reopen', 'workflow_probes',
    'pricing_reconciliation', 'permissions', 'client_export', 'internal_export',
    'backup_restore', 'crm_handoff', 'concurrency_staleness'})


def release_ready(evidence, candidate_sha256):
    """Missing, stale, failed, offline-only or different-build evidence blocks release."""
    if len(candidate_sha256) != 64 or any(c not in '0123456789abcdef' for c in candidate_sha256):
        return False
    return all(isinstance(evidence.get(g), dict) and
        evidence[g].get('status') == 'PASS' and
        evidence[g].get('build_sha256') == candidate_sha256 and
        evidence[g].get('environment') == 'development' and
        bool(evidence[g].get('evidence_ref')) and
        bool(evidence[g].get('tested_at_utc'))
        for g in REQUIRED_GATES)


def client_projection(saved, *, authorized, expected_version):
    """Synthetic output contract; caller must obtain authorization/version from server."""
    if authorized is not True:
        raise PermissionError('Authorization required')
    if saved.get('status') != 'Approved' or saved.get('version') != expected_version or saved.get('stale') is not False:
        raise ValueError('Exact current approved version required')
    floors = saved.get('flooring_types')
    if not isinstance(floors, list) or not floors:
        raise ValueError('Flooring output required')
    result, seen, total = [], set(), Decimal('0')
    for floor in floors:
        # Never copy arbitrary source dictionaries, metadata, descriptions or nested fields.
        if set(floor.get('public', {})) != {'flooring_type', 'scope', 'inclusions', 'exclusions'}:
            raise ValueError('Explicit reviewed public text fields required')
        public = floor['public']
        if any(not isinstance(v, str) for v in public.values()):
            raise ValueError('Public text must be strings')
        if not floor.get('id') or floor['id'] in seen:
            raise ValueError('Unique flooring identity required')
        seen.add(floor['id'])
        try:
            amount = Decimal(str(floor['sell_amount']))
        except (InvalidOperation, KeyError, ValueError):
            raise ValueError('Valid amount required')
        if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal('0.01')):
            raise ValueError('Nonnegative cent amount required')
        total += amount
        result.append({**public, 'amount': format(amount, '.2f')})
    if total != Decimal(str(saved['sell_total'])):
        raise ValueError('Saved total mismatch')
    return {'version': expected_version, 'flooring_types': result, 'total': format(total, '.2f')}


def manifest(root, relative_files):
    """Read-only exact-file backup inventory, refusing traversal and symlinks."""
    root = Path(root).resolve()
    files = {}
    for name in relative_files:
        path = Path(name)
        if path.is_absolute() or '..' in path.parts or str(path) in files:
            raise ValueError('Unique safe relative paths required')
        full = root / path
        if any((root.joinpath(*path.parts[:i])).is_symlink() for i in range(1, len(path.parts)+1)):
            raise ValueError('Symlinks not allowed')
        if not full.is_file() or not full.resolve().is_relative_to(root):
            raise ValueError('Missing or unsafe file')
        data = full.read_bytes()
        files[str(path)] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    if not files:
        raise ValueError('Empty backup not accepted')
    return {'format': 1, 'files': files}


def verify_restore(root, expected):
    """Byte verification only; referential integrity and native restore still required."""
    try:
        return manifest(root, list(expected['files'])) == expected
    except (ValueError, OSError, KeyError, TypeError):
        return False
