# Design inputs and redistribution boundary

This is a new board, not an imported EVM or an Argo fork. No TI schematic artwork, EVM CAD, Omron drawing, step model, local TidyBot board or vendor PDF is redistributed. The TI notices permit use of the references to develop applications of their devices but do not authorize arbitrary redistribution. Links and independent calculations/land placement are provided instead. The board embeds unmodified library footprint geometries from the KiCad project (KiCad libraries, [CC BY-SA 4.0 with design exception](https://www.kicad.org/libraries/license/)). New schematic symbols and board-level choices are original to this project.

| Primary source used locally | Applied material | Retrieved PDF SHA-256 |
|---|---|---|
| [TI BQ24133, SLUSAF7D](https://www.ti.com/lit/ds/symlink/bq24133.pdf) | Fig 10-1, Tables 10-1/2, pin table, temperature/LC/network design; §12 layout | `e9edd50ef4421c1e48c2e0b5aa1a840caa013f78f8ea68726006f4b8e2a8203a` |
| [TI BQ77915, SLUSCU0L](https://www.ti.com/lit/ds/symlink/bq77915.pdf) | Fig 9-11, Tables 6-1/2, recommended passives, current/temperature qualification | `b4c3be4ca64c0bd08b725e53538382c59dcc25a5dc455ffb827b8216dd42930d` |
| [TI CSD18535KCS](https://www.ti.com/lit/ds/symlink/csd18535kcs.pdf) | TO-220 G/D/S pinout, resistance, drive and voltage limits | `55894e8461dc3663fcd2eb1880b5dbd1056acc734b0b799e69c1faa305bd5e5b` |
| [Omron G2RL](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2rl.pdf) | high capacity G2RL-1-E SPDT (not G2RL-2); 12 V / 360 Ω coil, 16 A 24 V DC resistive contact | `89ce57abbc4b089234dd5e0d9dce7d6ea9e23765fbf01a64d1bf1252d96365fd` |
| [TI LM74700-Q1](https://www.ti.com/lit/ds/symlink/lm74700-q1.pdf) | DBV pin table, external capacitors and N-channel reverse-current disconnect | `e16b3a8c0023201fafa5825436f5f2dd6f885b92b84e65602b3f50d741c58b6f` |
| [TI BQ24133EVM guide, SLUU476](https://www.ti.com/lit/ug/sluu476/sluu476.pdf) | EVM BOM and §6 layout (switch loop, Kelvin sense) | `26a9c421075e849012f9af3f5b5300dfd3d0c206bedba8f0e95ffdd546ddc860` |
| [Vishay IHLP-2020CZ-01, doc 34280](https://www.vishay.com/docs/34280/ihlp-2020cz-01.pdf) | 3.3 µH electrical ratings and land pattern cross-check | `b021d65734fb9fda4c277ec1d6516d6dd43bb73d84db80fae6223531d6acd0cb` |

The relay suppressor is the bidirectional CA suffix in [Vishay SMAJ5.0A–SMAJ188A, document 88390](https://www.vishay.com/docs/88390/smaj50a.pdf), primary PDF SHA-256 `b8617e715805bb3293892c4636279eac57c1ef18e8c87a481cec1b802731b72d`. The RGY thermal-via footprint in KiCad's standard library itself cites the BQ24133 package drawing.

Freerouting v2.6.0 CLI was used locally after pre-routing the power and sense connections. [Official release and checksums](https://github.com/freerouting/freerouting/releases/tag/v2.6.0), Linux-x64 archive SHA-256 `dafccebde17577c6752e755eaba40504a6b37df03842b57be8b1bc9d17132445` verified against the release checksum file. No router binary or vendor design files are included. Native KiCad 10.0.8 was used for final zone fill and checks; see checks/.

The charge/load interlock, separate tap harness, board current targets, 3S selection, two independent contact probes and protected bus ideal diode are design decisions; TI's charger reference by itself does **not** protect or balance individual cells. This layout is not vendor-qualified or a copy of a proven layout. The local TidyBot BATTERY.md was consulted only for interface history; it describes a different off-board charger concept.
