# Review checklist

Project rules are in CLAUDE.md. Check these first, because they fail silently:

- A count without its denominator, or "unknown" reported as "rule absent".
- An experiment result used without checking which instructions the run loaded.
- An audited rule that can reach the judge as an instruction instead of quoted data.
- A model call where code could decide, or a call with no limit on the number of runs.
- History parsing that crashes on, or silently drops, an unknown record type.
- Files opened without `encoding="utf-8"` (the Windows default breaks Polish text).
- Real session content, secrets or personal paths in fixtures, docs or snapshots.
