# TidyBoard

**Selected engineering board: consolidated 104.850 × 132.549 mm, 12,659.685 mm².** [Open the native KiCad project](hardware/tidyboard/tidyboard.kicad_pro) · [selection, alternatives, costs and release holds](manufacturing/assembly/README.md) · [current inspection films, checks and BOM](hardware/tidyboard/checks/consolidated/) · [current private all-fitted CM5 views and public manifests](review/render-assets/consolidated/README.md). PCB SHA-256 `4eaa86f5acf7bbaae7441f4e3d3ff9c74b69a4cdc0847be98721392e21430aa6`.

This is a connected, 22-junction rounded profile, **not** the 95 × 100 trial or a four-corner target. It saves 6.23% router travel vs the previous public design; at lot 25 the tested 350 × 450 mm stock drops from four panels to three. [Independent Astra 6.2 extra-high review](review/render-assets/consolidated/ASTRA-XHIGH.md): accepted as a connected engineering fallback, not a radical size win or a production release. **Do not purchase for a build, fabricate, assemble or energize.** The modeled HS host has only ~4 mV VBUS margin and both loaded VCONN paths miss target. `checks/selected`, `review/selected`, `manufacturing/minsize/selected`, the [prior Astra review](review/selected/ASTRA-MINSIZE-XHIGH.md) and earlier plots/assembly coordinates are historical and must not be mixed with this board.

A compact Raspberry Pi CM5 carrier intended to power two USB-C peripherals and a 12 V serial bus servo from a protected, balance-charged 3S LiPo pack.

**[Historical independent Astra 6.2 extra-high review of the input integrated ECO](review/ASTRA-ECO-XHIGH.md): pass for engineering review; hold fabrication, purchasing, assembly and powered operation.** Both host VBUS paths calculate above 4.75 V at 1.5 A simultaneously in the specified hot DC model (J530: 4.768 V; J611: 4.755 V). Loaded VCONN falls below target, converter transient limits are unverified, and the matched CM5 sockets lack grouped-current qualification. The conditional pack budget requires ≥9.70 V at both converters and ≥85% conversion efficiency. No live battery or actuator is approved. The [earlier review](review/ASTRA-6.2-XHIGH.md) applies to the superseded CAD.

## Working on the design

Use the [Seeed Studio KiCad MCP server](https://github.com/Seeed-Studio/kicad-mcp-server) for design inspection, edits it supports, and rule checks. The upstream Argo v2 board is **KiCad 10**, not KiCad 9. The tested environment uses KiCad CLI and `pcbnew` **10.0.8** and Seeed server revision `0b445be8668c00b0d71315e74fa2f180bca686c2`.

On the project workstation, the server is registered as `kicad`. For direct CLI work, run `. "$HOME/.local/share/seeed-kicad-mcp/env.sh"` first; otherwise the OS may launch KiCad 9. Example MCPorter commands (`mcporter` below denotes the configured client):

```sh
mcporter list kicad
mcporter call kicad.get_pcb_statistics --args '{"file_path":"/absolute/path/board.kicad_pcb"}'
mcporter call kicad.run_erc --args '{"schematic_path":"/absolute/path/board.kicad_sch"}'
mcporter call kicad.run_drc --args '{"pcb_path":"/absolute/path/board.kicad_pcb"}'
```

On another machine, install KiCad 10 including its Python bindings and libraries. Install the pinned server revision in a virtual environment that can import those bindings, register `kicad-mcp-server` as a stdio MCP server, and verify both tool discovery and a real board read. Cross-check ERC/DRC with `kicad-cli`, including unconnected items and schematic parity. A passing rule check is not a battery-safety, USB-compliance, or thermal test.

Design references: [Azlan Works Argo CM5](https://www.crowdsupply.com/azlan-works/argo-cm5) and [Waveshare Bus Servo Adapter (A)](https://www.waveshare.com/product/raspberry-pi/hats/motors-relays/bus-servo-adapter-a.htm).
