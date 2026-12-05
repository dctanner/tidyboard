# Design inputs and redistribution boundary

This is a new board, not an imported EVM or an Argo fork. No TI schematic artwork, EVM CAD, Omron drawing, step model, local TidyBot board or vendor PDF is redistributed. The TI notices permit use of the references to develop applications of their devices but do not authorize arbitrary redistribution. Links and independent calculations/land placement are provided instead. The board embeds unmodified library footprint geometries from the KiCad project (KiCad libraries, [CC BY-SA 4.0 with design exception](https://www.kicad.org/libraries/license/)). New schematic symbols and board-level choices are original to this project.

| Primary source used locally | Applied material | Retrieved PDF SHA-256 |
|---|---|---|
| [TI BQ24133, SLUSAF7D](https://www.ti.com/lit/ds/symlink/bq24133.pdf) | Fig 10-1, Tables 10-1/2, pin table, temperature/LC/network design; §12 layout | `e9edd50ef4421c1e48c2e0b5aa1a840caa013f78f8ea68726006f4b8e2a8203a` |
| [TI BQ77915, SLUSCU0L](https://www.ti.com/lit/ds/symlink/bq77915.pdf) | Fig 9-11, Tables 6-1/2, recommended passives, current/temperature qualification | `b4c3be4ca64c0bd08b725e53538382c59dcc25a5dc455ffb827b8216dd42930d` |
| [TI CSD18535KCS](https://www.ti.com/lit/ds/symlink/csd18535kcs.pdf) | TO-220 G/D/S pinout, resistance, drive and voltage limits | `55894e8461dc3663fcd2eb1880b5dbd1056acc734b0b799e69c1faa305bd5e5b` |
| [Omron G2RL](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2rl.pdf) | high capacity G2RL-1-E SPDT (not G2RL-2); 12 V / 360 Ω coil, 16 A 24 V DC resistive contact | `89ce57abbc4b089234dd5e0d9dce7d6ea9e23765fbf01a64d1bf1252d96365fd` |
| [TI LM74700-Q1](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf) | DBV pin table, §7.3 capacitors and N-channel reverse-current disconnect | see linked document |

The charge/load interlock, separate tap harness, board current targets, 3S selection, two independent contact probes and protected bus ideal diode are design decisions; TI's charger reference by itself does **not** protect or balance individual cells. This layout is not vendor-qualified or a copy of a proven layout. The local TidyBot BATTERY.md was consulted only for interface history; it describes a different off-board charger concept.
