"""Locked population selector: old assemblies keep their original asset digest and tests."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ECO='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
def lock_for(sha):return HERE.parent/'harness-fuse/asset-lock.json' if sha==ECO else HERE/'asset-lock.json'
def work_lock(work):return lock_for(json.loads((work/'coverage.json').read_text())['board_sha256'])
def count(sha):return 247 if sha==ECO else 248
