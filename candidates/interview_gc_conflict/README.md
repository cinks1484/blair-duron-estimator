# Flooring interview GC-conflict candidate

Status: offline candidate, not installed or compiled in Zoho Creator.

This package fixes one boolean-grouping defect: the first GC schedule answer must not conflict with an initially empty day basis. A prior answer still conflicts when either its days or basis changes. The before file is the exact extracted function from the November 10 export; the candidate adds only two parentheses.

Six PowerShell expression regression cases were rerun successfully on November 13, 2026. These tests model the boolean expression, not the complete Deluge runtime. Run `pwsh -NoProfile -File test_gc_conflict.ps1` from this directory.

Native compile/save/reopen and saved-estimate tests remain required before release. No workflow, pricing, staffing, permission, or deployment changes are included. Source export SHA256 and function hashes are in manifest.json. Raw exports, customer records, credentials, and local user paths are excluded. This is a reviewed candidate package, not the full application or a deployment backup.
