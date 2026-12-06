# Local-Kelvin Mobile-7A — improved negative control, no release

Open `tidyboard.kicad_pro`. This is a complete, independently editable project, not a power patch to be fitted to the selected carrier. All current-bearing copper is on this board; an external passive protected distribution harness (or optional star) and safe brakes/park hardware remain system requirements. The previous `mobile7-candidate` article remains unchanged.

At the unchanged 7 A dual-host case, independently extracted hot mated VBUS improves from **4.190/4.145 V to 4.742/4.737 V**, still **below** 4.75 V. Loaded VCONN also fails. No calibration, production HEX, safe stop time or build authorization is supplied. Do not install the earlier AVR / EEPROM in this variant. Offline `firmware/main.c` expects a 150-count 6 A 5 V span vs 600 on the aggregate RUN sensor; the shunt's TCR already exceeds the measurement allocation. Intended limits are not operating grants. Do not order, program, energize or charge.

[Physical changes, native provenance, FEM decomposition and exact inspection replay](../../review/mobile7-integration/local/README.md). The inherited mechanical drawings are not an enclosure approval for this extended board.
