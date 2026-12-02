# M1.7C-N1R — diagnostic PID selection

Read-only scan covered every installed `C:\Windows\INF\*.inf` file and extracted parent-level `USB\VID_18D1&PID_xxxx` matches, excluding `&MI_` child-interface lines.

Observed unique parent PIDs: `0D02, 2C10, 2C11, 4D00, 4D07, 4E11, 4E21, 4E23, 4E40, 4E41, 4E42, 4EE0, 4EE7, 9001, 9008, 900E, 920C, D002, D00D, DDDD, DEED, F00D`.

`D003` and `D004` had no matching occurrence in that scan. N1R selects `D003` as the manual-only test PID. This is an installed-INF audit, not a guarantee against future driver packages, cached descriptors, or a different host.
