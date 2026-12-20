# EXP-1499 follow-up: Check tolerance names against typed dimensions (2026-12-20)

The feature ID and parameter name match an independent Keyword
dimension in 44 of 45 tolerance rows. Five also have one
matching guarded scalar in the indexed feature's RF window.
Only one row combines that scalar match with independently
bound same-configuration evidence.

That row belongs to feature 73 in `d799e9a3`, Config-5907.
Manager, header, native membership and stamp checks agree.
The CnfgObjs body starts at 168 in stream 2, and the RF
named scalar is at 24,367 in stream 7. Its nonzero nominal
word is absent at all 23 possible f64 starts inside the
30-byte payload. No immediate literal dimension tolerance
follows the RF scalar, and the file has no PMI stream.

The 43 PMI label matches in `1e794aad` do not supply a
same-configuration value witness. Its manager has two
competing rows, and the CnfgObjs tolerance groups carry no
named configuration link. None of the 43 labels supplies
a nonzero typed lower or upper variation. This leaves all
recorded body bytes unassigned; the XML match corroborates
the name, not a mode field or tolerance value.

## Replay

Use [EXP-1448](../../2026-12-20_v0.5-EXP1448.md) with the
original fixture corpus. Set `S=knowledge/evidence/scripts`
and `E=$S/EXP1499` in the dump root.

```sh
xzcat "$S/EXP1448/checked.json.xz" > native-membership.json
python -B "$E/check_cnfg_tolerance_scope.py" "$S" . "$E/original.json" native-membership.json
```

Compare [the redacted proof](cnfg-tolerance-scope.json).
The check reads ordinary CnfgObjs, RF, Keyword and semantic
PMI streams. It does not read display or ghost payloads.
