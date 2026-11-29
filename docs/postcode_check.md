# Postcode check

Run on 2026-10-12 with `scripts/check_postcodes.py`.

Every postcode in the dataset was looked up on postcodes.io (built from the ONS Postcode Directory). A postcode counts as real if it is current or terminated there. Real ones were replaced and the new ones checked again, until none was real.

| Round | Newly looked up | Real in the current set |
|---|---|---|
| 1 | 20 | 6 |
| 2 | 6 | 3 |
| 3 | 3 | 1 |
| 4 | 1 | 1 |
| 5 | 1 | 1 |
| 6 | 1 | 1 |
| 7 | 1 | 1 |
| 8 | 1 | 1 |
| 9 | 1 | 1 |
| 10 | 1 | 1 |
| 11 | 1 | 1 |
| 12 | 1 | 1 |
| 13 | 1 | 1 |
| 14 | 1 | 1 |
| 15 | 1 | 1 |
| 16 | 1 | 1 |
| 17 | 1 | 1 |
| 18 | 1 | 1 |
| 19 | 1 | 1 |
| 20 | 1 | 1 |
| 21 | 1 | 0 |

Final postcodes (none exist on postcodes.io):

- P01: NR2 7LT
- P02: SK7 7ZT
- P03: DE6 1UX
- P04: SA2 4GS
- P05: LE8 2NT
- P06: SK4 4XG
- P07: CA7 1ET
- P08: PL1 4UZ
- P09: DE6 6XD
- P10: SA3 1UN
- P11: LE6 9SQ
- P12: PL8 1WE
- P13: LE5 8UT
- P14: NR5 5TD
- P15: PL2 6LP
- P16: HD9 3DL
- P17: CA5 6ZR
- P18: HD8 6YN
- P19: HD3 5UN
- P20: NR8 4QE
