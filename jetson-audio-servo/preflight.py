"""Read-only KiCad 9+ screening for this reconstruction. Never generates order files."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
PROJECT = "Jetson-Audio-Servo"


def inspect(work, details):
    def run(*cmd):
        subprocess.run(
            ["kicad-cli", *cmd], cwd=work, check=True, stdout=subprocess.DEVNULL
        )

    # Keep any preferences or lock files written by KiCad away from the sources.
    shutil.copytree(ROOT, work, symlinks=True,
                    ignore=shutil.ignore_patterns("*.kicad_prl", "*-backups", ".git"))
    sch = PROJECT + ".kicad_sch"
    pcb = PROJECT + ".kicad_pcb"
    run("sch", "erc", "--format", "json", "-o", "erc.json", sch)
    run("pcb", "drc", "--schematic-parity", "--format", "json", "-o", "drc.json", pcb)
    run("sch", "export", "netlist", "--format", "kicadxml", "-o", "nets.xml", sch)
    erc = json.loads((work / "erc.json").read_text())
    drc = json.loads((work / "drc.json").read_text())
    netlist = ET.parse(work / "nets.xml")
    components = netlist.findall("components/comp")
    if not components or not erc["sheets"]:
        raise ValueError("Empty schematic or incomplete KiCad report")

    faults = Counter(
        item["type"] for sheet in erc["sheets"] for item in sheet["violations"]
    )
    drc_counts = {key: len(drc[key]) for key in (
        "unconnected_items", "violations", "schematic_parity"
    )}
    fit = [c for c in components if not any(
        p.get("name") in {"exclude_from_bom", "dnp"} for p in c.findall("property")
    )]
    unknown = [c.get("ref") for c in fit if re.search(
        r"\bTBD\b", c.findtext("value", ""), re.I
    )]
    nets = [n for n in netlist.findall("nets/net")
            if not n.get("name", "").startswith("unconnected-")]
    single = [n.get("name") for n in nets if len(n.findall("node")) < 2]
    board = (work / pcb).read_text()
    # Count KiCad board-level objects, not footprint keep-outs or graphics.
    copper = Counter(re.findall(r"(?m)^[ \t]\((segment|arc|via|zone)\b", board))
    print(f"KiCad {drc['kicad_version']} | {len(components)} references, "
          f"{len(fit)} BOM candidates, {len(unknown)} marked TBD")
    print(f"{len(nets)} named nets, {len(single)} with fewer than two endpoints")
    print("Board objects:", ", ".join(f"{k}={copper[k]}" for k in ("segment", "arc", "via", "zone")))
    print("ERC:", dict(faults))
    print("PCB:", drc_counts)
    if details:
        print("TBD:", ", ".join(unknown))
        print("Isolated labels:", ", ".join(single))
    if unknown or single or faults or any(drc_counts.values()) or not copper:
        print("BLOCKED: incomplete CAD. Do not order or power this board.")
        return 1
    print("Screen complete. Not a release: sourcing, CAM, fit and bench tests still require review.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="List TBD parts and isolated labels")
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as tmp:
            sys.exit(inspect(Path(tmp) / "board", args.details))
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, ET.ParseError) as error:
        sys.exit(f"BLOCKED: KiCad audit failed: {error}")
