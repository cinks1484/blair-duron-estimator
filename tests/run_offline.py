"""Run each documented offline suite without import-name collisions or zero-test discovery.

No network access, native execution, installation, deployment or external writes.
Run from the repository root: python -B tests/run_offline.py
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SUITES = ('candidates/crm_launch', 'candidates/labor_staffing',
          'candidates/cost_collection', 'candidates/pricing',
          'candidates/proposal_flow', 'release', 'tests/offline_integration')

if __name__ == '__main__':
    failures = []
    for suite in SUITES:
        print('\n=== ' + suite + ' ===', flush=True)
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v'], cwd=ROOT / suite)
        if result.returncode:
            failures.append(suite)
    print('\nOffline suite failures: ' + str(failures), flush=True)
    print('Native Deluge, current paid-day staffing, live source/permissions and deployment remain untested.', flush=True)
    raise SystemExit(bool(failures))
