"""Current native and authenticated private P2 compile. Override the private directory, never the expected revision."""
import os
from pathlib import Path
H='90394a26a1a07f6f98aa0972130e6511ef3bd14f0c0ec08f26de5a642e4209ac'
C=Path(os.getenv('AUDIO_NATIVE_PROOF',Path.home()/'.cache/tidyboard-audio-close-y4fEgN/native-p2/integrated'))
