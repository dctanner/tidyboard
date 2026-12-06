"""Offline check of the public ElRobotSysId M3 CSV cited in duty-evidence.md."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import statistics


M3_SHA256 = "1cadf5370eb48ed07b618555f895219cb2509fc78c2a0e2f0c43bf1953ddcd87"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="original bytes of public run 1795395590_none/M3.csv")
    args = parser.parse_args()
    data = args.csv.read_bytes()
    if hashlib.sha256(data).hexdigest() != M3_SHA256:
        parser.error("not the pinned original M3.csv; refusing to interpret")
    groups = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        groups.setdefault(row["test"], []).append(float(row["current_ma"]))
    print("test,register_samples,sample_mean_mA,highest_sample_mA")
    for name, values in groups.items():
        print(f"{name},{len(values)},{statistics.fmean(values):.1f},{max(values):.1f}")


if __name__ == "__main__":
    main()
