# Native validation — preservation stage

**Routing connectivity is complete for the carrier island. This is not a fabrication release.** USB, regulator/pack and servo circuits are external to this standalone project. One unresolved assembly interference remains.

| KiCad 10.0.8 check | Vendor export | Earlier carrier (`02f4280`) | Retained carrier (`5bae6c4`) |
|---|---:|---:|---:|
| DRC findings | 1130 | 798 | **24** |
| Unconnected items | 4 | 49 | **0** |
| Schematic parity differences | 284 | 0 | **0** |
| ERC findings | 743 | 55 | **54** |

Earlier counts are historical (vendor used its cached pours); current counts use freshly refilled pours. KiCad caps per-class reports: historical counts are not exhaustive. No exclusions/changed severities. The 24 findings are **1 error** (J101/CN2 KiCad courtyards overlap) and **23 warnings** (imported arc ends); there are no shorts, rule width/spacing, hole, mask or open-net findings. `check_retention.py` confirms both end centers of every warned arc contact other same-net copper on the same layer. Do not delete the arcs merely to silence the warning. One cannot infer assembly clearance from the absence of opens. The sole overlap is at the edge of the CM5 socket and the PCIe FPC anchor: the nominal CN2 housing edge and the J101 pad edge are only ~0.221 mm apart in X. Check connector tolerance, mated CM5/FPC body height, insertion, cable and assembly-tool clearance; relocate and re-qualify the FPC escape if necessary. Do not suppress this error.

Standalone ERC has **2 errors** for absent external +5V and GND drive, and **52** single-pin labels for port pins with no standalone loads. The modeled CM5 CN1.42 sources the real 3V3 output rail; CN1.43 is the parallel contact, CN1.39 is its VREF load. There is no fake flag replacing the missing +5V source. Verify rail sources, boot modes, USB, GPIO, and source/load directions in the final root schematic. An upstream *annotation* warning when exporting the untouched vendor netlist is expected.

## Reproduce (read-only)

```sh
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"
cd hardware/carrier
./validate_retention.sh /var/tmp/argo-carrier-check
```

This runs native ERC and refilled DRC including schematic parity with `--exit-code-violations`. Both return **5**, not zero. The wrapper normalizes only this expected code to run all checks; it fails for newly introduced violations or broken retention. [check_interfaces.py](check_interfaces.py) checks the complete native CM5 netlist/PCB pin map; the wrapper compares the CSV byte for byte. [check_retention.py](check_retention.py) compares vendor and derivative electrical parts, pad nets, original route geometry/UUIDs, source zone outlines, stack, module sockets and four NPTHs. A clean check is not SI, power-integrity or mechanical proof. Archived native JSON reports (`gzip -dc validation/carrier.{erc,drc}.json.gz`) and a real Seeed MCP board read live under `validation/`. See [RETENTION.md](RETENTION.md) for the fab model, placement changes and integration gates.
