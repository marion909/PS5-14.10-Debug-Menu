# AniketosHEN live on PS5 14.00 — full HEN stack ported and running

**Verified on retail PS5 firmware 14.00 — 2026-12-19.**

![AniketosHEN stats overlay live on the PS5 14.00 Home screen](assets/aniketoshen-14.00-home.jpg)

![★AniketosHEN Toolbox menu open on PS5 14.00](assets/aniketoshen-14.00-toolbox.jpg)

The injected **★AniketosHEN Toolbox** menu is also open on 14.00
([screenshot](assets/aniketoshen-14.00-toolbox.jpg)): HEN Update Manager &
Launcher, Payload Manager, Connect from PC & Phone, Content Install &
Management, Game Tools, Account & Remote Play, and x5Guard™.

After `probe757` leaves the stable stock `elfldr-v0.28` loader listening on
**TCP 9021**, the full **AniketosHEN v0.04w** homebrew/SDK stack can now run on
PS5 14.00:

- **AniketosHEN Daemon** started and logged `starting AniketosHEN (0x1400)`,
  `control_tcp: listening on 0.0.0.0:9048`,
  `Injecting toolbox into SceShellUI pid=60`,
  **`Toolbox online for SceShellUI pid=60 (ready protocol)`**, and
  `StartUp thread created!! - welcome to AniketosHEN`.
- **AniketosHEN Utilities (util)** started and logged
  `util daemon entered`, `starting AniketosHEN Utilities...`,
  `Loaded settings from /data/AniketosHEN/config.ini`, `Initializing cheat engine...`,
  and `[remote] ShellUI attached`.
- **Ports 9021 and 9048 are open**; the PS5 Home screen shows the live
  AniketosHEN overlay (Shell FPS 59.9, 1920×1080 viewport, CPU/SoC temps,
  fan duty, RAM/disk stats, **PS5 firmware 14.00**, local IP 192.168.1.185).

> **Port status / caveat.** This is the real AniketosHEN v0.04w stack running
> live on 14.00. The earlier prebuilt assets were patched in place for the
> 14.00 runtime offset switch; the stack is now also rebuilt cleanly from source
> with native 14.00 offsets and a fixed private `:9020` loader, and a single
> `bootstrapper.elf` send starts util + daemon + Toolbox automatically (see
> “Source rebuild and shutdown/reload stability” below). Reboot persistence and
> Linux boot remain future steps.

## What was patched for 14.00

The stock AniketosHEN v0.04w prebuilt SDK runtime lacked the 14.00 firmware
case in its `__kernel_init` switch. The 13.60 branch pattern
(`cmp 0x13600000` + `jne` + five data-base offsets) was converted to 14.00:

| Patch | Value |
|---|---|
| Firmware compare | `0x13600000` → `0x14000000` |
| Follow-up branch | NOP the 13.60 `jne` so 14.x falls through |
| `TEXT_BASE` | `-0xce0000` |
| `ALLPROC` | `+0x28d9ea0` |
| `SECURITY_FLAGS` | `+0xda4064` |
| `ROOTVNODE` | `+0x315b510` |
| `BUS_DATA_DEVICES` | `+0x20a8878` |

Patch locations:

- **Unpacker** (`AniketosHEN_1400.elf`): 1 occurrence patched; stock unpacker
  previously exited right after printing `AniketosHEN version=0.04w;` because
  the firmware switch returned `-ENOSYS`.
- **Embedded LZMA bootstrapper**: extracted from `AniketosHEN.elf` at file
  `0x84000..0x8676a2` (LZMA props `5d 00 00 00 04`, size `0x7e36a2`),
  decompressed to 46,305,160 bytes (SHA-1
  `ae5b3c58669f04afaf0909c739f5279f18dddac5`). It contained 9 occurrences of
  the old runtime switch (outer bootstrapper + 6 in embedded daemon + 1 in
  util + 1 in `onion_elfldr`); all were patched → `bootstrapper_packed_1400.elf`.
- **Bundled kstuff and ShadowMountPlus assets** already had 14.00 cases, so
  they were left unchanged.
- The patched `daemon_1400.elf` (23,759,560 bytes; 6 patched switches) and
  `util_1400.elf` (16,087,864 bytes; 1 patched switch) were extracted from the
  bootstrapper assets and sent directly over external socksrv 9021.

## Verified logs / evidence

### Unpacker reaches main
[`evidence/14.00-aniketoshen-unpacker.log`](evidence/14.00-aniketoshen-unpacker.log):
sending patched `AniketosHEN_1400.elf` over 9021 produced
`[AniketosHEN] info: AniketosHEN version=0.04w;`.

### Prebuilt binary bootstrapper run (earlier): private 9020 spawn timed out
[`evidence/14.00-aniketoshen-bootstrapper.log`](evidence/14.00-aniketoshen-bootstrapper.log):
46 MB patched bootstrapper logs `boot level normal`, `boot step: util`,
`util ready timeout -- continuing`, `boot step: daemon`,
`daemon ready timeout -- continuing`, `boot step: toolbox wait`, `boot step: done`.
The embedded private loader is alive on loopback `127.0.0.1:9020` — sending
[`onion_elfldr_1400.elf`](evidence/14.00-aniketoshen-onion-loader-check.log)
reported `bind 127.0.0.1:9020 failed: Address already in use`.

### Daemon / Toolbox live
[`evidence/14.00-aniketoshen-daemon.log`](evidence/14.00-aniketoshen-daemon.log)
(sent `daemon_1400.elf` over 9021, persistent socket):

```text
[AniketosHEN] info: [JB] runtime active: PID/vnode monitoring, jailbreak=on
[AniketosHEN] info: control_tcp: listening on 0.0.0.0:9048 (PC shutdown)
[AniketosHEN] info: [plugin-bridge] listening on /system_tmp/onionhen/ipc/shellui_plugin_bridge
[AniketosHEN] info: runtime supervisor started (:9021 recovery -> :9020 -> util)
[AniketosHEN] info: [plugins] startup: discovered=0 running=0 started=0 failed=0
[AniketosHEN] info: Activating toolbox...
[AniketosHEN] info: Injecting toolbox into SceShellUI pid=60
[AniketosHEN] info: [plugin-bridge] ShellUI connected
[AniketosHEN] info: Toolbox online for SceShellUI pid=60 (ready protocol)
[AniketosHEN] info: StartUp thread created!! - welcome to AniketosHEN
```

### Utilities / ShellUI remote attached
[`evidence/14.00-aniketoshen-util.log`](evidence/14.00-aniketoshen-util.log)
(sent `util_1400.elf` over 9021):

```text
[AniketosHEN utils] info: util daemon entered
[AniketosHEN utils] info: =========== starting AniketosHEN Utilities... ===========
[AniketosHEN utils] info: Loaded settings from /data/AniketosHEN/config.ini
[AniketosHEN utils] info: Initializing cheat engine...
[AniketosHEN utils] info: [remote] ShellUI attached
```

## How to reproduce on 14.00 (prebuilt binary-patch path)

1. Run `probe757` (stock `elfldr-v0.28` at TCP 9021) as in
   [HOMEBREW_LOADER_14.00.md](HOMEBREW_LOADER_14.00.md).
2. Wait for `VERDICT <pid>` and confirm **TCP 9021** is open.
3. Send `daemon_1400.elf` over TCP 9021 using a **persistent socket**
   (23.8 MB takes ~1.8 s; keep reading logs). Wait for `Toolbox online for
   SceShellUI` and port 9048 open.
4. Send `util_1400.elf` over TCP 9021 (16.1 MB; keep reading logs). Wait for
   `starting AniketosHEN Utilities...` and `[remote] ShellUI attached`.
5. The PS5 Home screen stats overlay and port 9048 confirm the HEN stack is live.

Large payloads need a generous socket timeout (the 46 MB bootstrapper took
~3.5 seconds), and the accepted socket carries stdout/stderr logs.

## Source rebuild and shutdown/reload stability (2026-12-19)

The HEN stack was rebuilt from AniketosHEN source (`xS3Cx/AniketosHEN`
`029bca4d`, dirty) with the local 14.00-capable PS5 SDK
(`/tmp/opencode/ps5sdk`). The prebuilt pacbrew v0.41.1 SDK `crt1.o` only has
the 13.60 `__kernel_init` case and produces payloads that exit before `main`
on 14.00; the locally built SDK has the 14.00 case. Homebrew curl/OpenSSL/
libpsl/zstd/zlib headers, static libraries and the CA bundle were taken from
the pacbrew `ps5-payload-dev.tar.gz` release.

Source changes (full patch in
[`artifacts/aniketoshen-1400/AniketosHEN-source-1400.patch`](artifacts/aniketoshen-1400/AniketosHEN-source-1400.patch),
build notes in [`artifacts/aniketoshen-1400/BUILD_INFO.md`](artifacts/aniketoshen-1400/BUILD_INFO.md),
and rebuilt binaries attached to release
[`14.00-aniketoshen-source`](https://github.com/MotoSquid/PS5-14.00-Debug-Menu/releases/tag/14.00-aniketoshen-source)):

- `libhijacker/source/offsets.cpp`: 14.00–14.23 and missing 12.x/13.x
  `allproc`/`security_flags`/`qa_flags`/`utoken_flags`/`root_vnode` cases.
- `bootstrapper/source/bootstrap_safety.cpp`: `kKstuffMaxFirmware` raised to
  `0x14230000`.
- `libonion_elfldr/source/elfldr.c`: stock v0.28 spawn logic backported
  (`pt_breakat` after `kernel_dynlib_entry_addr(pid,1)` + 15, heap `-1`,
  eboot `main_offset` 58/63 by firmware).
- Build fixes for Clang 23 (`-Wc2y-extensions`,
  `-Wdeprecated-literal-operator`, `operator""_sv`).

Verified via stock `elfldr-v0.28` socksrv on TCP 9021. `shutdown_aniketoshen.py`
stops util, the private `:9020` loader and SceShellUI, then exits the daemon
while leaving v0.28 socksrv on 9021 alive. After the bootstrapper's documented
~65–80 s ShellUI settle window, a single send of the rebuilt
`bootstrapper.elf` (46,488,536 B, SHA-1
`4b3cd8595d1c9504cb4f9411bcc2d758ba0576ce`) starts the whole chain again,
including a fresh rebuilt private loader, util and daemon.

- **Cycle 1** (`safe -> normal`, 2026-12-19 13:57):
  [`evidence/14.00-aniketoshen-rebuilt-reload-1-safe-to-normal.log`](evidence/14.00-aniketoshen-rebuilt-reload-1-safe-to-normal.log).
  Logged `boot level normal (previous safe, unfinished=0, restarted=0,
  ended by the user=0)`, `boot step: util` at t=4.22 s, `daemon` t=5.34 s,
  `toolbox wait` t=6.47 s, `done` t=6.73 s, EOF 6.86 s.
- **Cycle 2** (normal -> normal, 2026-12-19 13:59):
  [`evidence/14.00-aniketoshen-rebuilt-reload-2-normal-to-normal.log`](evidence/14.00-aniketoshen-rebuilt-reload-2-normal-to-normal.log).
  Logged `boot level normal (previous normal, unfinished=0, restarted=0,
  ended by the user=1)`, `util` t=3.94 s, `daemon` t=5.06 s, `toolbox wait`
  t=6.26 s, `done` t=6.93 s, EOF 6.93 s. Port 9048 open; PS5 Home screenshot
  confirmed the live AniketosHEN stats overlay (`Shell FPS 57.9`, firmware
  14.00) and no crash.
- **Cycle 3** (final rebuilt artifact, normal -> normal, 2026-12-19 14:03–14:05):
  [`evidence/14.00-aniketoshen-rebuilt-reload-3-final-normal-to-normal.log`](evidence/14.00-aniketoshen-rebuilt-reload-3-final-normal-to-normal.log).
  Shutdown accepted at 14:03:52, settled 78 s, sent at 14:05:10; logged
  `boot level normal (previous normal, unfinished=0, restarted=0, ended by the
  user=0)`, `util` t=3.94 s, `daemon` t=5.06 s, `toolbox wait` t=6.19 s,
  `done` t=6.46 s, EOF 6.57 s. Port 9048 open; PS5 Home screenshot confirmed
  the live AniketosHEN stats overlay (`Shell FPS 59.9`, firmware 14.00) and no
  crash.

All three cycles reached normal mode, cleared the previous safe-mode marker,
and completed without panic or system-error modal. Toolbox subpages, Connect
from PC and Payload Manager have not yet been retested against the rebuilt
stack.

### Reproduce with the source-built bootstrapper

1. Run `probe757` and wait for `VERDICT` plus **TCP 9021** open.
2. Send the rebuilt `bootstrapper.elf` (46,488,536 B) over TCP 9021 in one
   send (generous socket timeout). It starts the rebuilt embedded private
   loader on loopback `:9020`, then util, daemon and the ShellUI Toolbox.
3. Wait for `boot step: util` → `daemon` → `toolbox wait` → `done` (about
   6–7 s in the verified cycles), confirm port 9048 is open and the Home
   overlay is live.
4. For a shutdown/reload, run `scripts/shutdown_aniketoshen.py`, wait the
   documented ~65–80 s ShellUI settle window, then send `bootstrapper.elf`
   again over TCP 9021.

## Source-rebuilt artifacts for 14.00

Attached to release
[`14.00-aniketoshen-source`](https://github.com/MotoSquid/PS5-14.00-Debug-Menu/releases/tag/14.00-aniketoshen-source)
and indexed in
[`artifacts/aniketoshen-1400/`](artifacts/aniketoshen-1400/)
(`AniketosHEN-source-1400.patch`, `BUILD_INFO.md`, `SHA1SUMS`,
`bootstrapper.elf.sha1`, `bootstrapper.elf.lzma.size`):

| File | Size | SHA-256 |
|---|---:|---|
| `AniketosHEN.elf` | 8,803,888 B | `3fc04728a50cca66bb616b3dcf31c1b6f0a3a196a9e44d037590aed958f25041` |
| `bootstrapper.elf` | 46,488,536 B | `d1486196b5eeaf7a92d00ab0e831f4a489cd2e4ddd7bea5d87e56ce6636befd8` |
| `daemon.elf` | 23,924,856 B | `62a1ad922264e10f986caf77f8b510ed2aada85d7a008e85bf7098e5f8458489` |
| `util.elf` | 16,090,456 B | `40323039b7f558695a952f6f5af228704ca334713b10f1c404b9caa5c3816c3b` |
| `shellui.elf` | 6,110,256 B | `0a28d55c18db81b4607b513a4355521515312fbefd360c0dfb49357bbda11922` |
| `onion_elfldr.elf` | 132,776 B | `b1e91f03624fb93a21f643e4c7e7d0b99ae0ff02d1ec7c7caa1e21f2c2951105` |
| `bootstrapper.elf.lzma` | 8,261,133 B | `aa86736392e6fce69ff2d9fdaf4551d5a792384a767621a686e1c9613c290d52` |
| `AniketosHEN-source-1400.patch` | 9,339 B | `21854b3b68b166fa1ed3f77ff6d230256be41c48777a02dd0896f40f4949569b` |

## Patched artifacts (prebuilt binary port)

Attached to release
[`14.00-aniketoshen`](https://github.com/MotoSquid/PS5-14.00-Debug-Menu/releases/tag/14.00-aniketoshen):

| File | Size | SHA-256 |
|---|---:|---|
| `AniketosHEN_1400.elf` | 8,813,968 B | `54528b6f74973c123724799474877f88199ad89ca7d033d45aa77f402c4d643a` |
| `bootstrapper_packed_1400.elf` | 46,305,160 B | `d18da922bcb0f762273394e2779b1e7506d78bf13939e29464f015e40eb9438b` |
| `daemon_1400.elf` | 23,759,560 B | `fba300dc6120e0e1b7f0ef5f5e69c5675e05301efda7d7843fcc6b10c2b64e98` |
| `util_1400.elf` | 16,087,864 B | `7c74461ffccef0032afa1f02dfbac4b8d365914edfa5c775055e4362c9371866` |
| `onion_elfldr_1400.elf` | 132,576 B | `5ffe0b1bb40a5cddceec2e26e0de346f6ae9fe6e0c34cbfb8376f3c46c8661fd` |

## Remaining work

- Private loopback `:9020` loader auto-start is now validated with the
  source-rebuilt loader (fresh `9020` after shutdown, no "already available").
- Exercise Toolbox subpages, Connect from PC and Payload Manager against the
  rebuilt stack, and decide whether to enable/test kstuff on 14.00.
- Reboot persistence and the Linux boot path remain future stages.

## Credits

**The deepest respect and thanks to the [AniketosHEN](https://github.com/xS3Cx/AniketosHEN) authors —
the HEN we ported to PS5 14.00:**

- **AlexZero** — author/maintainer of AniketosHEN (Shell Menu and its styles,
  Home/System look, customization, HEN button, tabs, fonts/avatars, cheats/info/trophy tools, artwork).
- **Andriushka.exe (`negus_fire`)** — co-author/maintainer of AniketosHEN
  (Payload Manager, HEN Update Manager & release flow, configurable Home tabs, Toolbox reorganisation).
- Project repository: [xS3Cx/AniketosHEN](https://github.com/xS3Cx/AniketosHEN) (v0.04w assets used here).

AniketosHEN is a fork of [OnionHEN](https://github.com/aydencharles/onionHEN)
(麒麟/0xp0co and contributors), built on
[etaHEN](https://github.com/LightningMods/etaHEN) by LightningMods and inspired
by [GoldHEN](https://github.com/GoldHEN/GoldHEN) by SiSTR0. Bundled/referenced
components include [kstuff-lite](https://github.com/EchoStretch/kstuff-lite)
(EchoStretch, sleirsgoevy), [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus)
(drakmor), [libhijacker](https://github.com/astrelsky/libhijacker) (astrelsky),
[NineS](https://github.com/buzzer-re/NineS) (buzzer-re), and
[elfldr](https://github.com/ps5-payload-dev/elfldr) / PS5 Payload SDK (John Törnblom).

The stable TCP 9021 loader is stock `elfldr-v0.28` from the elfldr project,
loaded by `probe757`. Original Galberik userland exploit by
[Andrew-dll](https://github.com/Andrew-dll); stale-GPU-PTE / PF_ROUTE KASLR
writeup and JIT direction by
[mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e).
