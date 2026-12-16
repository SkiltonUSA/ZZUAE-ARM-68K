# ZZUAE 1.0.2 Beta verification

16 December 2026 • A4000TX with ZZ9000

## Release contents

The [AmiPkg record](../installer-refresh-inputs.json) separates the updated
68020 player from the retained standard 68000, FPU and Cyclone players.
The launcher and 68020 player matched the [production files](../production-102.json)
on the A4000TX. The 1.0.1 installer previously tested for
[migration and drawer layout](install-layout/README.md) used the same Install
script, helper binaries, trust key and recipe.

The catalogue signature, archive round trip, full application checksum index,
installed README, component documents and launcher version passed verification.
An intentionally mismatched 68020 binary was rejected before signing.

## Graphics regression checks

The ARM instruction-model checks used the 68020 ELF recorded in the
[production manifest](../production-102.json). These are correctness checks.
For measured hardware performance, see the [Banshee comparisons](copper-spans/combat.md).

| Check | Result |
| --- | --- |
| NEON colour fill | 192 length, colour and alignment cases passed, including guard bytes and preserved registers |
| AGA events | 10 PAL and NTSC bitplane and Copper cases passed |
| Copper spans | 18 matched AGA cases passed against the build without deferred output |
| Audio pressure | Four PAL and NTSC comparisons matched across skipped and presented frames |

The [installed Banshee intro check](../launcher-102.md#a4000tx-installation-check)
covered 1,200 guest frames. Longer combat sequences can still slow down and
produce audio gaps.

## Physical installer check

The signed AmiPkg was extracted to a temporary RAM drawer on the A4000TX.
The dependency checks found MUI, Picasso96, both ZZ9000 board functions,
lowlevel.library and AHI. Catalogue verification and the component SHA-256
check passed. Both fresh and repeat installations returned zero. On each pass,
16 executable and document hashes matched and AmiPkg doctor reported
all 33 ZZUAE files healthy. Neither pass replaced existing scanline tools.
The production drawer was left in place.

Installer SHA-256
`317ef3d83267c60d6d5b7c17c2379d37eb7dcf8acc0ec56682868cdf4ada42af`
