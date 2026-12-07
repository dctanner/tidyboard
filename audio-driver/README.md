# Ordered SD_MODE for the dedicated CM5 audio population

**Required software, not verified operation.** `tidy-codec.c` replaces the stock codec only; it keeps the pinned `rpi-simple-soundcard` machine and DesignWare I²S CPU/DMA drivers. The machine looks up the **platform device** `voicehat-codec` and **DAI** `voicehat-hifi`. The [board overlay](../review/audio-system/tidy-audio.dts) keeps that root node name, supplies a **new OF compatible** `tidyboard,ordered-voicehat`, and specifies **RP1 GPIO17 active-high = CM5 contact 50 = CN1.25 → U1002.4**. Stock `googlevoicehat-soundcard` instead sets GPIO16. Use neither the vendor overlay, an override of these pins, nor two codec modules. Capture and playback are both stereo S32_LE/48 kHz. No new pin, supply or volume allowance.

### What STOP means

In [the pinned stock driver](https://github.com/raspberrypi/linux/blob/3dd2c2c507c271d411fab2e82a2b3b7e0b6d3f16/sound/soc/bcm/googlevoicehat-codec.c) a dequeued worker can pause, let `cancel_delayed_work` and STOP's low finish, then unconditionally write high. Capture can keep the clocks running. The replacement uses the same spinlock for desired state, delay deadline **and** non-sleeping GPIO set/readback. See [`sdmode.h`](sdmode.h):

* Probe checks the GPIO before setting output low: active-high, non-sleeping only. The actual pinned RP1 chip declares `.can_sleep = false`. A sleepable expander is **rejected**, never serviced in an atomic PCM trigger. No synchronously waiting on a worker under the lock or in the trigger. On RP1 the set uses posted `writel_relaxed`; the subsequent provider read includes a store barrier and an MMIO read of the same device before lock handoff. Its digital sample is **not** a voltage/analog mute measurement.
* Playback START/RESUME/PAUSE_RELEASE from off sets a new jiffy deadline and schedules work (~5 ms setting, rounded in ticks, not a precision clock). A pending/started old callback checks the **current** request and deadline under lock, and requeues for the remaining ticks if early. Duplicate START while wanted is idempotent. A delayed scheduler can enable later, not on a guaranteed wall-clock boundary.
* Playback STOP/SUSPEND/PAUSE_PUSH clears desired and issues low **under that same lock**; if high was already in progress, it precedes low. No stale callback can issue a later high after that STOP without a newer eligible playback command. Trigger calls from capture never change the gate; clocks and RX can continue. Concurrent playback commands take effect in lock-acquisition order. If a later START wins, the gate can of course return high after its new deadline.
* On card unbind, close the gate and write low under lock; then drain delayed work synchronously **outside** the lock in removal context. Component teardown precedes descriptor release. A clean rebind after drain starts off. Platform shutdown permanently retires the gate before draining, even against subsequent triggers/bind attempts.

This orders software writes on a healthy, bound, correctly configured RP1; it does **not** certify instantaneous silence, pad voltage below 80 mV, audio-tail latency, glitch-free clock start, suspend behavior, or mute on crash/hung-high/another driver. The 750 Ω shunt cannot defeat an actively high GPIO. Use an independent inhibit for fault survival. Qualification still includes boot, resets, short streams, capture-running stops, suspend, xrun, unbind and amp/speaker/load measurements. No hardware interaction here.

### Replay — build and stage only (Linux, no target attached)

Use a native host C compiler, ARM64 GNU cross compiler **11.4.0** and binutils **2.38**, normal kernel host prerequisites (`make`, `flex`, `bison`, `m4`, `bc`, dev headers), `xz`, GNU coreutils, `readelf`, `modinfo`, `depmod`, DTC and `curl`. Add `/sbin` to PATH if necessary. The build intentionally fails if recreating the embedded config changes Kconfig options. A different host toolchain may not reproduce it. We used Ubuntu jammy-updates cross-tools extracted privately; for a relocated compiler/sysroot, set `KBUILD_CC="aarch64-linux-gnu-gcc --sysroot=/absolute/private/sysroot"`. Don't install anything on a running Pi.

```sh
# From repository root. All generated artifacts are OUTSIDE Git on disk.
D=$PWD/audio-driver
export TMPDIR="$HOME/.cache/tidy-audio-build"
mkdir -p "$TMPDIR"; df -hT "$TMPDIR"; export PATH="/sbin:$PATH"
I="$TMPDIR/inputs"; mkdir -p "$I"
K=3dd2c2c507c271d411fab2e82a2b3b7e0b6d3f16
F=676efed1194de38975889a34276091da1f5aadd3
R=6.12.25-v8-16k+; M=snd-soc-googlevoicehat-codec; U="https://raw.githubusercontent.com/raspberrypi/firmware/$F"
# Optional source acquisition; skip network when the checked cache is available.
curl -fsSL "https://codeload.github.com/raspberrypi/linux/tar.gz/$K" -o "$I/linux.tar.gz"
curl -fsSL "$U/extra/Module_2712.symvers" -o "$I/Module.symvers"
curl -fsSL "$U/modules/$R/kernel/kernel/configs.ko.xz" -o "$I/configs.ko.xz"
curl -fsSL "$U/modules/$R/kernel/sound/soc/bcm/$M.ko.xz" -o "$I/$M.ko.xz"
(cd "$I" && sha256sum -c "$D/inputs.sha256")
cc -std=c11 -Wall -Wextra -Werror -pthread "$D/test-order.c" -o "$TMPDIR/test-order"
timeout 5 "$TMPDIR/test-order"
bash "$D/build-offline.sh" "$I" > "$TMPDIR/kbuild-result"
KO=$(awk '/^OFFLINE module:/{print $3}' "$TMPDIR/kbuild-result")
```

`build-offline.sh` extracts the **actual embedded image config** from `configs.ko.xz`, generates matching headers and host tools, sets `ARCH=arm64 LOCALVERSION=+`, installs the published CM5 `Module_2712.symvers` into that private build tree, and invokes `make ... M=<private module src> W=1 modules`. No stale objects, unversioned `modules_prepare`-only build, running host headers, or invented vermagic. See [`Makefile`](Makefile).

**Exact image install, to a disposable staging root only:** supply the pristine `modules/6.12.25-v8-16k+` directory from the pinned firmware snapshot. For example, with a fresh `$I`:

```sh
curl -fsSL "https://codeload.github.com/raspberrypi/firmware/tar.gz/$F" -o "$I/fw.tar.gz"
(cd "$I" && echo '6eec37086202a11b2d5d936233c198292aa9628f869714708bdd8c358bb45e85  fw.tar.gz' | sha256sum -c - && tar -xf fw.tar.gz "firmware-$F/modules/$R")
bash "$D/stage-offline.sh" "$I/firmware-$F/modules/$R" "$KO"
```

The script creates a **new private root**, replaces exactly `lib/modules/6.12.25-v8-16k+/kernel/sound/soc/bcm/snd-soc-googlevoicehat-codec.ko.xz` there, reindexes with `depmod -b`, and verifies path resolution, decompressed bytes and alias. It stages `overlay-artifact/tidy-audio.dtbo` separately, not in `/boot`. It neither runs `modules_install` into `/` nor loads anything. For any separately authorized image integration, use these exact replacement bytes, module indexes and **only** this audio overlay with the matching physical R1000 audio strap. Check every bootable root, module search path/overrides and initramfs: no stock copy, stock built-in, stale early module, vendor overlay, GPIO override, or conflicting SPI/DAI owner. **The unique compatible alone is insufficient:** platform matching also has a device-name fallback. Rebuild/revalidate on firmware/package updates; keep stock software for unrelated HATs elsewhere, not as a fallback in this dedicated image. Respect image module-signing/boot policy; do not bypass it to load an unsigned test artifact. In legacy population retain original J105 configuration with no audio overlay. No deployment or verified binding/streaming.

### Offline checks and license

[Build/ordering receipt](../review/audio-system/evidence/ordered-build.md), [merged DT evidence](../review/audio-system/evidence/cm5-apply.json), [electrical caveats](../review/audio-system/README.md). The host shim compiles the **same** gate, command routing and lock/worker routines as Kbuild. Its semaphores force a worker at the final high write while STOP/close contend; an intentionally unsynchronized stock-order negative control ends high. This tests logic, not kernel timing or the pad.

GPL-2.0-only, see [COPYING](COPYING). The DAI/DAPM contract derives from the pinned Raspberry Pi Linux `sound/soc/bcm/googlevoicehat-codec.c`, Peter Malkin / Google, Copyright 2016; the board-specific gate, OF match, tests and staging are changes. This is not a Google or Raspberry Pi release.
