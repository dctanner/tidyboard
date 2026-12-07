# Reproduce without connecting hardware

All generated DTBs, exported netlists, tool caches etc. go to a private disk-backed working directory. The CM5 audio population now requires [the replacement runtime module, pinned Kbuild, and offline image install](../../audio-driver/README.md) in addition to this DT; no vendor GPIO16 overlay or stock codec/driver override. Only the GPIO17/CN1.25/U1002.4 mapping is selected. Neither these checks nor a module build verifies operation. Do not install anything in `/boot`, load an overlay, access sound/GPIO devices or modify the physical carrier. This is a CM5+CM5IO **base DTB**, not a proof that an arbitrary flashed image, config.txt overlay combination or kernel has the same properties.

From repository root on Linux, with Bash, Python 3, DTC/`fdtoverlay` and KiCad's Python interpreter available:

```sh
A=$PWD/review/audio-system
export TMPDIR="$HOME/.cache/tidyboard-audio-system-tmp"
W="$HOME/.cache/tidyboard-audio-system-inputs"
mkdir -p "$TMPDIR"; df -h "$TMPDIR"
bash "$A/fetch.sh" "$W"          # optional network acquisition, then use cache offline
(cd "$W" && sha256sum -c "$A/inputs.sha256")
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"
kicad-cli --version              # 10.0.8
python3 "$A/check-dt.py" "$W"  # compiles AND applies to the unmodified real DTB; drops temporary output
/usr/bin/python3 "$A/check-pins.py" hardware/lowz-select hardware/audio-select
python3 "$A/corners.py"
python3 "$A/pcm.py" test
```

In a split workspace replace `hardware/audio-select` with the *read-only* selection clone's native project directory. With only the base, omit that second path for the Argo and low-Z checks. Pin checker copies the sources inside `$TMPDIR` before CLI export; checks pin/net **intent and pad labels**, not routing. The recorded candidate `pcb_sha256` identifies the exact sampled layout; if placement/routing changes, rerun the same tests on that new hash. The DNP attribute and 750 Ω SD_MODE were checked in the exported native XML. A font fallback warning and pcbnew duplicate image-handler notices don't assert a failure of these tests. This does not replace ERC/DRC, physical copper continuity, RF/EMC or manufacturing review.

If the distro tools are absent, they can be **extracted**, not installed: on a Debian/Ubuntu system matching the host arch, `cd "$TMPDIR"; apt download device-tree-compiler libfdt1; mkdir -p dttools; for f in *.deb; do dpkg-deb -x "$f" dttools; done`; prepend `$TMPDIR/dttools/usr/bin` to PATH and `$TMPDIR/dttools/usr/lib/$(dpkg-architecture -qDEB_HOST_MULTIARCH)` to LD_LIBRARY_PATH. Otherwise use existing DTC (tested 1.7.2). These are software-only commands; nothing is bought, flashed or enabled.

To keep a **local review artifact**, not deploy it:

```sh
dtc -@ -I dts -O dtb -o "$TMPDIR/tidy-audio.dtbo" "$A/tidy-audio.dts"
fdtoverlay -i "$W/bcm2712-rpi-cm5-cm5io.dtb" -o "$TMPDIR/merged-cm5.dtb" "$TMPDIR/tidy-audio.dtbo"
fdtget "$TMPDIR/merged-cm5.dtb" /__symbols__ i2s_clk_producer
fdtget "$TMPDIR/merged-cm5.dtb" /voicehat-codec sdmode-gpios
```

The check asserts the replacement's OF compatible, external phandles, exact `i2s0` group/pins, TX (`rp1_dma`, 0x20) and RX (`rp1_dma`, 0x1f) using the `rp1.h` binding. It tests three modified merged DTBs: duplicate RX=TX, wrong provider, swapped IDs. It also checks SDMODE provider/line/polarity/drive-strength, and disabled consumer/SPI1. It diffs *every* resolved node/property against the original: two added nodes, edits only to producer's status, sound-card identity/controller/status and symbol alias. Scans all enabled default pinctrl groups for competing owners; does **not** infer ownership by userspace GPIO claims or other boot overlays absent from this blob. A proper target image must not use SPI1, `audremap`, DPI, PWM, second I²S or another sound-card overlay that grabs these pins. Do not load the vendor `googlevoicehat-soundcard` overlay before or after this one, change `sdmode-gpios`, or let stock modules in an initramfs/updates directory override the replacement. In legacy mode remove this overlay entirely and restore the matching original header pinctrl; no software-only mode switch. Read boot EEPROM config, image/kernel versions, overlays and DT for any future physical qualification rather than assuming this signed-off combination.

For approved future ALSA integration the encodings are explicit: capture `hw:<card>,0` S32_LE × 2 @48000; feed raw frames to `pcm.py capture >left.s24le` (no resampling; ignore initial settling). Playback **input file only**, `pcm.py play <mono-48000.s16le >"$TMPDIR/test-48000x2.s32le"`. No automatic device opening, no bare `speaker-test`, no boot install command, no output-level entitlement from that conversion. Confirm dry-rendered content/no DC/overrange and hardware mute before any separately authorized live work.

Registered Seeed `kicad.get_schematic_info` was also invoked read-only on `hardware/lowz-select/io.kicad_sch` via configured MCPorter: reported 10 components, 34 nets, 0 subordinate sheets in that sheet. Example: `node "$HOME/jelly/node_modules/mcporter/dist/cli.js" --config "$HOME/.jelly/mcporter.json" call kicad.get_schematic_info file_path:"$PWD/hardware/lowz-select/io.kicad_sch"`. A sheet statistic is not an RP1 binding or a full hierarchical netlist. For that reason the proof uses a native KiCad XML export, PCB pads and audited kernel sources, not an autogenerated generic device tree.
