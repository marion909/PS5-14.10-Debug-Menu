<p align="center">
  <img src="assets/banner.png" alt="Galberik Userland" width="100%">
</p>

# PS5 Galberik Userland

<p align="center">
  <img src="https://img.shields.io/badge/platform-PS5-003791?style=for-the-badge&logo=playstation&logoColor=white" alt="platform">
  <img src="https://img.shields.io/badge/firmware-13.60%20%7C%2014.00%20%7C%2014.10-2ea44f?style=for-the-badge" alt="firmware">
  <img src="https://img.shields.io/badge/privilege-userland%20(uid%201)-orange?style=for-the-badge" alt="privilege">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge" alt="license"></a>
</p>

WebKit exploit for the PlayStation 5 User's Guide WebView, firmware 13.60
through 14.10, with a PS5 14.00/14.10 extension covering kernel read/write,
Debug Settings, unsigned `jitshm` code execution, a compiled C payload, an
ELF64 loader, and AniketosHEN.

<p align="center">
  <img src="https://img.shields.io/badge/PS5%2014.00%20Debug%20Settings-UNLOCKED-8957e5?style=for-the-badge" alt="14.00 Debug Settings unlocked">
  <img src="https://img.shields.io/badge/PS5%2014.00%20ELF64%20LOADER-PROOF-2ea44f?style=for-the-badge" alt="14.00 ELF64 loader proof">
  <img src="https://img.shields.io/badge/PS5%2014.00%20JIT%20CODE%20EXEC-UNSIGNED%20USERLAND-1f883d?style=for-the-badge" alt="14.00 unsigned JIT code execution">
</p>

> ## Milestone: Debug Settings + ELF64 loader + AniketosHEN source-rebuilt on PS5 14.00 🎉
>
> **2026-12-19:** **AniketosHEN v0.04w is rebuilt from source and running live
> on PS5 14.00.** After `probe757` boots stock `elfldr-v0.28.elf` and leaves
> **TCP 9021** open, a **single send** of the source-built `bootstrapper.elf`
> (46,488,536 B) auto-spawns the full stack through the rebuilt private `:9020`
> loader: **daemon** (`starting AniketosHEN (0x1400)`,
> `control_tcp: listening on 0.0.0.0:9048`,
> `Toolbox online for SceShellUI pid=60`, `StartUp thread created!!`) and
> **util** (`starting AniketosHEN Utilities...`, `[remote] ShellUI attached`).
> The PS5 Home screen shows the live AniketosHEN stats overlay
> ([screenshot](assets/aniketoshen-14.00-home.jpg); firmware 14.00, Shell FPS
> 59.9, temps/fan/RAM/disk/IP), the injected **★AniketosHEN Toolbox** menu is
> open ([screenshot](assets/aniketoshen-14.00-toolbox.jpg): HEN Update Manager &
> Launcher, Payload Manager, Connect from PC & Phone, Content Install &
> Management, Game Tools, Account & Remote Play, x5Guard™), and ports
> **9021 + 9048** are open. Three shutdown/reload cycles reached normal mode
> cleanly (`boot step: done` in 6.6–7.0 s, no timeouts, no panic/system-error).
> We are in **Stage 10 of 11 (in progress)** on the
> [progress roadmap](ROADMAP_14.00.md):
>
> 1. **Debug Settings true physical write (`probe722`).** The probe extends the
>    userland chain with a stale-GPU-PTE kernel read/write path and performs a
>    true physical write to the protected kernel `LOAD2` debug-flag page via GPU
>    DMA (patches the process GPU `vmid` 8 KB leaf for a copy page to point at
>    `S`'s physical frame, copies the modified page, restores the leaf). No CPU
>    PTE remap is needed, so the change survives closing/leaving the User's Guide
>    while the console stays on (until reboot). The earlier `probe714` PTE-remap
>    path remains as an automatic fallback.
> 2. **Unsigned userland code execution + ELF64 loader proof (`probe723`–`730`).**
>    The chain unlocks `jitshm`, maps executable RX + writable RW aliases, runs
>    hand-written shellcode, then executes a compiled freestanding C payload, and
>    finally parses and executes a static ELF64 (`probe730`): header + one RX
>    `PT_LOAD` validated, file copied into the `jitshm` mapping, entry called with
>    the payload context. It returns `"HOME"` after checking loop sum, memory
>    magic, libkernel `getpid`, and a notification call.
> 3. **Overnight ELF loader + real `AniketosHEN.elf` entry proof (`probe731`–`745`).**
>    The loader now handles multi-segment ELF64 PIE, BSS, `RELATIVE` relocations,
>    `JUMP_SLOT`/NID imports, real libc/libkernel calls (`malloc`, `memset`,
>    `memcpy`, `strlen`, `free`, `getpid`, notification), and chunked 64 KB /
>    256 KB images with XHR binary fetch. `probe745` loaded the real 8.8 MB
>    `AniketosHEN.elf` (3 `PT_LOAD`, 439 `RELATIVE`, 81 imports / 78 NIDs) into
>    a `0x888000` jitshm and executed its real `_start` (`entryOk=1`,
>    `CODEEXEC=1`, `VERDICT 84`). This is an **entry proof**: `kpipe`/`kdata`
>    were zero, so AniketosHEN took its `-14` path and needed a diagnostic
>    epilogue patch to return cleanly — full HEN boot is the next stage.
> 4. **Real `payload_args` + kernel R/W `elfldr` init (`probe748`–`749`).**
>    `probe749` creates real `pipe2`/IPv6 UDP sockets, performs the
>    `kernel_overlap_sockets`/kpipe lookup through forged-fd kernel R/W, and
>    builds real `payload_args` (`kpipe_addr=0xffffb7d871b12400`,
>    `kdata=0xffffffff95370000`, `sys_dynlib_dlsym=libk+0x1ba50`). Raw syscall
>    649 confirmed `sdk_ps5_ver=0x14000039` (14.00), and with a 14.00 runtime
>    offset compatibility patch, real `elfldr` `__crt_start` → `payload_init`
>    completed and returned **0** (`entryOk=1`, `CODEEXEC=1`, `VERDICT 110`).
>    Full AniketosHEN/HEN stack (`main`/bootstrapper) is next; AniketosHEN also
>    needs the same 14.00 runtime compatibility patch.
> 5. **Stable homebrew ELF loader + TCP 9021 payload execution (`probe757`).**
>    Stock `elfldr-v0.28.elf` has native 14.00 offsets and a fixed `elfldr_spawn`
>    (`pt_breakat(libkernel+15)`, eboot `main_offset=63`, separate `socksrv`
>    process). `probe757` loads it, reaches `entryOut=0`/`CODEEXEC=1`/`VERDICT
>    124`, and leaves **TCP 9021 open** after the probe returns. Standalone ELF
>    payloads sent over 9021 ran on 14.00: `hello_thunk.elf` wrote
>    `HELLO_VIA_THUNK\n`, and `net_thunk.elf` called back with
>    `NET_PAYLOAD_OK_FROM_PS5\n` on TCP 1234. Use the `payload_args` syscall
>    thunk (`libkernel getpid + 0xa`); inline `syscall` stalled.
> 6. **AniketosHEN v0.04w live + source-rebuilt on 14.00 (`ANIKETOSHEN_14.00.md`).**
>    Stock AniketosHEN prebuilt runtime lacked the 14.00 firmware case in its
>    `__kernel_init` switch; it was first patched in place for 14.00 offsets and
>    patched `daemon_1400.elf` + `util_1400.elf` ran over TCP 9021. The stack
>    was then **rebuilt from source** (`xS3Cx/AniketosHEN` `029bca4d` +
>    `AniketosHEN-source-1400.patch`) with a locally built 14.00 PS5 SDK:
>    `libhijacker/source/offsets.cpp` gets 14.00–14.23 offsets,
>    `kKstuffMaxFirmware` is raised to `0x14230000`, and `libonion_elfldr`
>    backports stock v0.28 spawn logic (`libkernel_entry+15` breakpoint, heap
>    `-1`, eboot `main_offset` 58/63). One 46,488,536 B `bootstrapper.elf` send
>    now auto-spawns util + daemon + ShellUI Toolbox (pid 60) + Home overlay;
>    three clean shutdown/reload cycles reached normal mode with ports
>    9021/9048 open.
>
> **Full process, evidence, and step-by-step how-to:**
> [DEBUG_SETTINGS_14.00.md](DEBUG_SETTINGS_14.00.md),
> [CODE_EXEC_ELF_14.00.md](CODE_EXEC_ELF_14.00.md),
> [HEN_LOADER_14.00.md](HEN_LOADER_14.00.md),
> [HOMEBREW_LOADER_14.00.md](HOMEBREW_LOADER_14.00.md), and
> [ANIKETOSHEN_14.00.md](ANIKETOSHEN_14.00.md).
> **Progress visual from retail 14.00 → Linux:**
> [ROADMAP_14.00.md](ROADMAP_14.00.md).
>
> **Scope:** this is a **temporary per-boot** kernel write and a live
> **source-rebuilt AniketosHEN v0.04w stack via TCP 9021** — the full HEN stack
> auto-spawns from a single bootstrapper send and survives clean
> shutdown/reload, while Toolbox/kstuff retesting, reboot persistence and the
> Linux boot path remain next. **After `VERDICT`, short-press PS → Control
> Center → Home, then open Settings from Home → ★Debug Settings.** After a
> reboot, run the probe again.
>
> **Expect a few attempts:** the fd-table tail reclaim is probabilistic.
> `probe722` adds a c2/P2 tail fallback, dual-donor free in round 9, and slot
> flag bits that preserve `FREAD`/`FWRITE`; `probe730`+ constructs the ELF
> `Uint8Array` lazily inside the map step to preserve heap behavior. On a tail
> or tableB miss (`ready=0`, `leak=none`, or `hit=-1`), close and reopen the
> User's Guide for a fresh WebContent process and retry. Avoid `location.reload()`
> (it reuses the stale heap); a hard power-cycle between stubborn runs is fine.
> On a live armed bridge, [`scripts/probe_retry.py`](scripts/probe_retry.py)
> automates that fresh-WebContent retry (Circle → Cross only after a confirmed
> miss). During an active probe with a stalled log it answers the browser's
> occasional "stop loading the page?" prompt with **No** (Left → Cross) so the
> probe can finish, and stops when a successful VERDICT leaves TCP 9021 open.
> It recovered a `pid81` miss on retry `pid85` (`hit=4096`, `verifyOk=1`,
> `rootFinal=1`) and later runs unassisted on retries `pid102`, `pid105`, and
> `pid111`. See [`PROBE_RETRY_14.00.md`](PROBE_RETRY_14.00.md) for setup and
> `--ps5` / `--host-log` / `--bridge-dir` options
> ([pid111 log](evidence/14.00-probe-retry-auto-pid111.log)).
>
> **Special thanks to [Andrew-dll](https://github.com/Andrew-dll) (`@Andriushkajs`)**,
> who originally posted the
> [galberik-userland](https://github.com/Andrew-dll/galberik-userland) userland
> exploit — this milestone builds directly on his chain. **Huge respect and
> thanks to [mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e)**
> for the public PS5 14.00 stale-GPU-PTE / PF_ROUTE KASLR writeup that gave us
> the kernel read path, the stability suggestions that helped land the physical
> write, and the `jitshm`/one-shot JIT direction. **And the deepest thanks and
> respect to the [AniketosHEN](https://github.com/xS3Cx/AniketosHEN) authors —
> **AlexZero** (author/maintainer) and **Andriushka.exe (`negus_fire`)**,
> co-author/maintainer (GitHub [xS3Cx](https://github.com/xS3Cx)) — for the HEN
> stack we ported to 14.00**, built on OnionHEN (麒麟/0xp0co and contributors),
> etaHEN (LightningMods), and GoldHEN (SiSTR0).

<h2 align="center">NOT A FULL JAILBREAK YET!</h2>

## Progress at a glance — retail 14.00 → Linux

**Current: Stage 10 of 11 (in progress) — source-rebuilt AniketosHEN v0.04w live on PS5 14.00 (single bootstrapper send auto-spawns private `:9020` loader + daemon + ShellUI Toolbox pid 60 + util + Home overlay; 3 clean shutdown/reload cycles, ports 9021/9048 open) via stable `elfldr-v0.28` loader.**

| # | Stage | Status |
|---:|---|---|
| 1 | Retail stable 14.00 baseline | ✅ |
| 2 | WebKit userland entry (`CSSFontFace` UAF → ARW + ROP syscalls) | ✅ |
| 3 | Kernel R/W + root + cap62 (stale GPU PTE + forged fds) | ✅ |
| 4 | Debug Settings true physical write (GPU-vmid 8 KB leaf + DMA) | ✅ |
| 5 | Unsigned `jitshm` JIT code execution + compiled C payload | ✅ |
| 6 | Minimal ELF64 loader (parse header/`PT_LOAD`, call entry) | ✅ |
| 7 | ELF64 PIE + `RELATIVE` + `JUMP_SLOT`/NID + real imports + 256 KB images | ✅ |
| 8 | Real `AniketosHEN.elf` + `elfldr` load + relocate + `_start` entry proof | ✅ entry proof / 🟡 full HEN boot |
| 9 | Real `payload_args` + kernel R/W `elfldr` init + stable TCP 9021 loader | ✅ |
| 10 | **Source-rebuilt AniketosHEN live on 14.00** (single-send bootstrapper → rebuilt `:9020` loader + daemon + ShellUI Toolbox + util + Home overlay; 3 clean reloads) | ✅ live / 🟡 retest + persistence next |
| 11 | Linux boot on 14.00 (hypervisor/bootloader + kernel/drivers) | ⬜ final goal |

Full details, evidence table, caveats, and Mermaid diagram:
[ROADMAP_14.00.md](ROADMAP_14.00.md).

> **Scope.** The base Galberik chain stays in userland (`CSSFontFace` UAF +
> native ROP syscalls inside the sandboxed WebContent uid 1 process). The
> 14.00 extension (`payload.probe757.js`) adds a kernel read/write primitive, a
> temporary GPU-vmid-leaf physical write to kernel debug flags, a probe714
> PTE-remap fallback, unsigned `jitshm` code execution, a compiled C payload, an
> ELF64 PIE loader with relocations/imports, real AniketosHEN/`elfldr` entry
> proofs, real `payload_args` + kernel R/W `elfldr` init, a stable `elfldr-v0.28`
> TCP 9021 loader, and a **source-rebuilt AniketosHEN v0.04w stack live on 14.00**
> (single-send bootstrapper, daemon, ShellUI Toolbox, util, Home screen overlay;
> 3 clean shutdown/reload cycles). Toolbox/kstuff retesting, reboot persistence
> and Linux boot remain next.

## Overview

The chain targets a `CSSFontFace` lifetime use-after-free (WebKit bug 312202),
turns the reclaimed object into an arbitrary userland read, builds a CFI-valid
native callback, and executes a returning ROP chain that performs `getpid` and
`sceKernelSendNotificationRequest`.

The UAF is in the `FontFaceSet::load` path: while the native frame holds
`matchingFaces`, a synchronous `FontFace.loaded` resolution runs author script
that removes the `@font-face` rule. On pre-fix builds the face is released and
reclaimed by a 192-byte `ArrayBuffer`; on fixed builds the `Ref` keeps it alive.

The relevant upstream change is `db05eacaeb0c` (cherry-pick `37857d26`), which
replaces `Vector<std::reference_wrapper<CSSFontFace>>` with
`Vector<Ref<CSSFontFace>>` in `FontFaceSet::load`.

## Firmware support

| Firmware | WebKit build | Offsets | Heap geometry | Status |
|---|---|---|---|---|
| `13.60` | `Neko.1340` (`e63acdc1…`) | verified | device-calibrated | reference profile |
| `14.00` | `Neko.1400` | verified against dumps | device-calibrated | tested on device; Debug Settings physical write + ELF64/HEN loader + **source-rebuilt AniketosHEN v0.04w live on 14.00** |
| `14.10` | `Neko.1400` | verified against dumps | device-calibrated | tested on device; Debug Settings physical write + JIT + elfldr TCP 9021 + AniketosHEN (14.00-patched assets) live via `payload.probe1410.js` |
| `14.20`+ | — | — | — | patched upstream, not supported |

`14.00` and `14.10` NKWebKit LOAD segments are byte-identical, so the WebKit
offsets are shared.

## Requirements

- A PS5 on one of the vulnerable firmware versions.
- A host on the same LAN with Python 3.
- Network access from the console to the host for DNS and HTTPS.

## Quick start

```sh
git clone https://github.com/marion909/PS5-14.10-Debug-Menu.git
cd PS5-14.10-Debug-Menu
sudo python3 host.py --ps5 <PS5_IP>
```

`host.py` starts the fake DNS server (UDP 53) and the HTTPS host (TCP 443),
serves the exploit page and provides the HEN push endpoints (`/hen/status`,
`POST /beacon/HEN_LOAD`). The page shows a **Jailbreak** button; the exploit
only starts when you press it. After a successful run a second screen lets you
choose the HEN to load:

- **AniketosHEN** — `artifacts/aniketoshen-1400/daemon_1400.elf` +
  `util_1400.elf`, pushed by `host.py` over TCP 9021 in two stages.
- **nexHEN** — currently **disabled** in the UI. The v1.10 ELF is included
  under `artifacts/nexhen/` (see its README) but should not be loaded over a
  running AniketosHEN.

`--ps5` is optional; without it `host.py` uses the IP of the console that
opened the page. `python3 host.py --help` lists `--port`, `--dns-port`, `--ip`,
`--ps5` and `--no-dns`; `PS5_HOST_PORT`, `PS5_DNS_PORT` and `PS5_IP` provide
the same defaults through the environment.

This repository's 14.00 probe is the default POC
(`window.POC_SCRIPT = 'payload.probe757.js'` in `document/en/ps5/index.html`).
On firmware 14.10, `src/main.js` automatically selects
`payload.probe1410.js` when the default is configured; see
[14.10-DEBUG-MENU.md](14.10-DEBUG-MENU.md) for the verified 14.10 Debug
Settings, JIT, elfldr TCP 9021 loader, and AniketosHEN walkthrough. For the
upstream base notification demo, change it to `payload.js`.
See [ANIKETOSHEN_14.00.md](ANIKETOSHEN_14.00.md) for the live AniketosHEN
14.00 port / evidence / patched artifacts,
[HOMEBREW_LOADER_14.00.md](HOMEBREW_LOADER_14.00.md) for the stable
`elfldr` TCP 9021 loader / payload execution walkthrough,
[HEN_LOADER_14.00.md](HEN_LOADER_14.00.md) for the overnight loader /
`elfldr` / `payload_args` walkthrough,
[CODE_EXEC_ELF_14.00.md](CODE_EXEC_ELF_14.00.md) for the code-execution /
ELF64-loader details, and
[DEBUG_SETTINGS_14.00.md](DEBUG_SETTINGS_14.00.md) for the Debug Settings
physical-write walkthrough.

For a public server that remote testers can use with only one DNS setting
(no laptop server or YouTube), see [`Tester/README.md`](Tester/README.md) and
[`Tester/server.py`](Tester/server.py). The Tester server injects the HEN
provider URLs into the page; the same HEN selection screen uses a browser pull
via socksrv (`127.0.0.1:9021`) instead of a host-side push.

`sudo` is required on Linux and macOS to bind `443` and `53`. On Windows run
`py host.py` (or `python host.py`) without elevation, and allow Python through
the firewall once so the console can reach the HTTPS host.

The address comes from the default route. With a VPN or several adapters the
wrong one can be picked, so pass `--ip` or `PS5_IP` to override it. Use
`--no-dns` when DNS is handled by another host.

On the console:

1. Settings → Network → Set Up Internet Connection → Advanced → DNS:
   primary = host IP, secondary = `0.0.0.0`.
2. Settings → User's Guide, accept the untrusted certificate once.
3. Press the big **Jailbreak** button in the middle of the page. The exploit
   does **not** run automatically on page load; wait for the status message
   and keep User's Guide open.
4. On success the page switches to the HEN chooser. Select **AniketosHEN
   laden**, then **immediately back out to the Home screen** with **Circle /
   PS → Home** and stay there. AniketosHEN's daemon injects the Toolbox into
   SceShellUI only while the Home screen is active; leaving User's Guide open
   on the status page makes the injection fail and can crash SceShellUI.
   `host.py` pushes daemon + util in the background; watch the `[HEN]` lines in
   the host terminal (or reopen User's Guide later to see the status) until
   `live`. The Toolbox / overlay appears on the Home screen.
5. **After a PS5 reboot, wait about 2 minutes** until the Home screen and
   SceShellUI have fully settled before opening User's Guide and loading
   AniketosHEN. Loading it too early can crash SceShellUI; `host.py` detects a
   reboot (and also applies a conservative 110 s settle window after its own
   start) and temporarily blocks the HEN push with a countdown message.
6. Never load AniketosHEN on top of another running HEN (e.g. nexHEN). If
   another HEN was loaded, reboot the PS5 first; `host.py` refuses conflicting
   loads when it sees the other HEN's ports.

On a miss or failed HEN load, close User's Guide completely with **Circle**,
wait briefly, then reopen it with **Cross** (fresh WebContent process). Do not
use `location.reload()`.

HEN push from `host.py` writes its progress to the terminal (`[HEN] ...`) and
to the page status. The daemon is only followed by the util push after the
daemon explicitly logs `Toolbox online` / `StartUp thread`; if that injection
fails, no util is sent and the console is left untouched with a restart hint.

## Chain

```mermaid
flowchart TD
    A["User's Guide JavaScript"] --> B["FontFace.prototype.then re-entrancy"]
    B --> C["style.remove() frees the CSS-backed CSSFontFace"]
    C --> D["192-byte ArrayBuffer reclaim"]
    D --> E["Arbitrary userland read via CSS serialization"]
    E --> F["libSceNKWebKit base from the client address point"]
    F --> G["CFI-valid CSSFontFace client callback"]
    G --> H["Two stack captures and one returning pivot"]
    H --> I["getpid + sceKernelSendNotificationRequest"]
    I --> J["Normal return to JavaScript"]

    classDef entry fill:#003791,stroke:#003791,color:#ffffff;
    classDef exit fill:#1f883d,stroke:#1f883d,color:#ffffff;
    class A entry;
    class J exit;
```

## Checking the result

The page prints progress to the on-screen console and sends one beacon per
step. A successful run ends with:

- `VERDICT <pid>` — the chain completed and `<pid>` is the `getpid()` result;
- a system notification reading `Galberik Userland. @Andriushkajs` (or
  `Squids Userland. @motosquid` when using this fork's `payload.js`);
- `POC ret=…` when the POC plan made additional native calls.

For the 14.00 Debug Settings probe (`payload.probe722.js`), success also shows:

- `P722H ... rootOk=1` — uid/euid/gid/egid 0 and capability 62 obtained;
- `P722V6 ...|newLeaf=...` and `P722VP ...|ret=0` — GPU vmid 8 KB leaf patched
  to `S`'s physical frame;
- `P722G2 ...|match=1` — GPU DMA wrote the real `LOAD2` page and kernel reads
  show the new flags;
- `P722K ... verifyOk=1|rootFinal=1` — verification and cleanup passed;
- `P722$ ... gpuDirect=1|phase=cleanup|err=0` — final probe summary;
- **Settings → ★Debug Settings** visible and openable on the console.

The earlier PTE-remap probe (`payload.probe714.js`) reports `P714RB ... match=1`
and `P714$ ... copyOk=1` instead.

For the code-execution / ELF64 loader probe (`payload.probe730.js`), success also shows:

- `P730G2 ...|match=1` — the `probe722` GPU-DMA physical debug-flags write succeeded;
- `P730J2 ...|bitsOk=1` — live credential flags 61/62 and `cred+0x82` bit 7 set;
- `P730JX step=map ...|elfOk=1|eEntry=0x90|ePh=1|pFilesz=0x15a|entry=...` —
  ELF64 header/`PT_LOAD` parsed and entry computed;
- `P730JX step=write ...|w=346|r=346|ok=1` — ELF copied into the `jitshm` map;
- `P730JX step=call ...|ret=0x484f4d45|retOk=1|pidOk=1|notifyOk=1|sumOk=1|memOk=1|CODEEXEC=1`
  — compiled C payload ran and returned `"HOME"`;
- `P730$ ...|gpuDirect=1|jxOk=1|elfOk=1|phase=cleanup|err=0` — final summary.

For the overnight `elfldr` probe (`payload.probe749.js`), success also shows:

- `P749FW ...|raw=...20:0x14000039...|ok=1` — raw syscall 649 reports firmware
  14.00 (`0x14000039 & 0xffff0000 = 0x14000000`);
- `P749KP step=setup1|pipeRet=0|sockM=8236|sockV=8237|pipe=8234,8235|ok=1`
  and `P749KP step=write ...|pipeFile=...|kdata=...|ok=1` — real kernel R/W
  sockets/pipe setup;
- `P749JX step=entry|eax=0x0|ret=0x0|outRaw=0x0|out=0|entryOk=1|CODEEXEC=1` —
  real `elfldr` `payload_init` completed and returned 0;
- `P749$ ...|verifyOk=1|rootFinal=1|cleanup=8234|err=0` — final summary.

For the stable homebrew loader probe (`payload.probe757.js`, tags `P756*`):
success ends with `P756JX step=entry ...|out=0|entryOk=1|CODEEXEC=1`,
`P756K ...|verifyOk=1|rootFinal=1`, and `VERDICT 124` (or current PID); after
that **TCP 9021 stays open** and accepts ELF payloads. Sending
`hello_thunk.elf` returns `HELLO_VIA_THUNK\n`; `net_thunk.elf` calls back to
PC `:1234` with `NET_PAYLOAD_OK_FROM_PS5\n`.

Useful markers when diagnosing a failure:

| Marker | Meaning |
|---|---|
| `VERDICT` | final result or failure code |
| `SETTER_RETURN` | the native callback returned to JavaScript |
| `PIVOT_POST` | the stack pivot completed and the ROP chain ran |
| `POC` | the extra POC call was executed |
| `STAGE_STOP` | the native stage aborted; the message carries the reason |

## POC API

POCs are served scripts under `document/en/ps5/src/poc/`. The harness always
prepends a `getpid` syscall; `poc_run()` returns additional calls. The file is
loaded with a cache-busting query during native stage boot (phase 2), so editing
it and reloading the User's Guide is enough to try a new plan.

```js
function poc_syscall(id, args = []) { ... }
function poc_call(address, args = []) { ... }

function poc_notify(request) {
  return poc_call(native_context.targets.notify_fn, [0, request, 0xc30, 0]);
}

function poc_run() {
  const request = malloc(0xc30);

  write32(request + 0x10, 0xffffffff);
  write32(request + 0x2c, 1);
  write_string(request + 0x2d, 'Galberik Userland. @Andriushkajs');
  write_string(request + 0x42d, 'cxml://psnotification/tex_icon_system');

  return [poc_notify(request)];
}
```

Native calls are synchronous: the JavaScript thread blocks until the ROP chain
returns. Bulk I/O from a POC would need its own thread (`thr_new`) and a
completion channel rather than an `await`.

POC scripts may also define `poc_prepare()` (runs once after stack capture,
before the main chain) and `poc_finish()` (runs after the chain). Post-pivot
`native_call()` is not reliable on this build, so probes keep their syscalls in
the main chain. The one-call template `payload.probe6.js` is the shape to use
for Phase 2: `getpid` plus one syscall. Set `window.POC_SCRIPT` in
`document/en/ps5/index.html` to select a plan; the default is `payload.js`.
`SANDBOX_MAP.md` contains the Phase 1 results and `KERNEL_ROADMAP.md` the path
from the userland chain to kernel access.

## Offsets

### 13.60

`13.60` uses the `Neko.1340` WebKit build (`e63acdc1…`).

| Field | 13.60 |
|---|---:|
| `wk_client_ap` | `0x3249a78` |
| `wk_function_ap` | `0x313e550` |
| `wk_function_slot2` | `0x7e0c00` |
| `wk_fake_client_vtable` | `0x32497f0` |
| `wk_pivot` | `0x2ab6cbe` |
| `wk_capture` | `0x2ab6c9b` |
| `wk_ret` | `0x1750` |
| `wk_pop_rax_ret` | `0x22a12c6` |
| `wk_pop_rdi_ret` | `0x288b2` |
| `wk_pop_rsi_ret` | `0x1ee7a` |
| `wk_pop_rdx_ret` | `0xfa7a2` |
| `wk_pop_rcx_ret` | `0x80597` |
| `wk_pop_r8_ret` | `0x25624d0` |
| `wk_pop_r9_ret` | `0x24535d2` |
| `wk_store_rax_ret` | `0x3881f` |
| `wk_pop_rsp_ret` | `0xa1138` |
| `wk_errno_got` | `0x334e230` |
| `wk_strerror_got` | `0x334e250` |
| `lk_errno` (`__error`) | `0xf7d0` |
| `lk_close` (syscall stub) | `0x1c310` |
| `lk_notify` | `0x48b0` |
| `lc_strerror` | `0x7b730` |

### 14.00 / 14.10

`14.00` and `14.10` share the WebKit-side offsets and the `libkernel` values.

| Field | 14.10 | 14.00 |
|---|---:|---:|
| `wk_client_ap` | `0x324db28` | `0x324db28` |
| `wk_function_ap` | `0x3145ab0` | `0x3145ab0` |
| `wk_function_slot2` | `0x7e0b60` | `0x7e0b60` |
| `wk_fake_client_vtable` | `0x324d8a0` | `0x324d8a0` |
| `wk_pivot` | `0x2ab821e` | `0x2ab821e` |
| `wk_capture` | `0x2ab81fb` | `0x2ab81fb` |
| `wk_ret` | `0x1750` | `0x1750` |
| `wk_pop_rax_ret` | `0x3c71e` | `0x3c71e` |
| `wk_pop_rdi_ret` | `0x288b2` | `0x288b2` |
| `wk_pop_rsi_ret` | `0x1ee7a` | `0x1ee7a` |
| `wk_pop_rdx_ret` | `0x29420c` | `0x29420c` |
| `wk_pop_rcx_ret` | `0x80537` | `0x80537` |
| `wk_pop_r8_ret` | `0x8ce1c` | `0x8ce1c` |
| `wk_pop_r9_ret` | `0x80536` | `0x80536` |
| `wk_store_rax_ret` | `0x385af` | `0x385af` |
| `wk_pop_rsp_ret` | `0xa1488` | `0xa1488` |
| `wk_errno_got` | `0x3352240` | `0x3352240` |
| `wk_strerror_got` | `0x3352260` | `0x3352260` |
| `lk_errno` (`__error`) | `0xf890` | `0xf890` |
| `lk_close` (syscall stub) | `0x1c500` | `0x1c500` |
| `lk_notify` | `0x49a0` | `0x49a0` |

Static checks performed while deriving these values:

- every gadget was checked byte-for-byte (`pop reg; ret`, `mov [rdi], rax; ret`,
  `mov rsp, rdi; ret`, …);
- `wk_function_ap + 0x10` is the relocation addend `0x7e0b60`;
- `wk_client_ap` and `wk_fake_client_vtable` resolve to real relocation-backed
  vtables with `.text` pointers;
- `wk_errno_got` and `wk_strerror_got` are import stubs `push 0xd` / `push 0x11`,
  matching the 13.60 import indices for `__error` and `strerror`;
- `lk_close + 7` is `mov r10, rcx; syscall`;
- `lk_notify` is the `deviceId -> fd -> write` wrapper with `EINTR` retry.

The heap calibration indices are not derivable from the binaries; they are
device- and build-specific and live in `src/firmware/calibration/<version>.js`.

## Logging

Everything goes to the console of the Python process:

| Line | Content |
|---|---|
| `[LOG] beacon <tag> <data>` | one line per beacon |
| `[LOG] <method> <path> <code>` | HTTP request served by `host.py` |
| `>> ...` | fake DNS activity from `scripts/fakedns.py` |

## Troubleshooting

- **Page does not load after the certificate prompt.** Reopen User's Guide; a
  fresh console profile asks again.
- **DNS does not resolve.** Check the fake DNS lines in the server console and
  confirm the temporary DNS config maps `manuals.playstation.net` to the host address.
  The console DNS must point at the host, with `0.0.0.0` as secondary.
- **Port already in use.** `host.py` exits when it cannot bind `443` or `53`.
  Stop the other service, or move the ports with `--port` / `--dns-port` and
  forward them on the router; the console itself always targets `443`/`53`.
- **Unreliable runs.** Reliability depends on the WebContent heap state. Close
  and reopen User's Guide so each attempt runs in a fresh process.
- **Jailbreak button does nothing / page never starts the exploit.** The page
  intentionally waits for the **Jailbreak** click. If the button is disabled
  after a failure, close User's Guide with Circle and reopen it with Cross.
- **PS5 crashes when loading AniketosHEN.** The most common cause is staying
  inside User's Guide after clicking **AniketosHEN laden**: the daemon must
  inject into SceShellUI while the **Home screen** is active. After the click,
  immediately press **Circle / PS → Home** and stay on the Home screen. Other
  causes: loading it during the first ~2 minutes after a cold boot (SceShellUI
  not ready yet), or loading it on top of another HEN such as nexHEN. Reboot
  the PS5, wait about 2 minutes at the Home screen, run Jailbreak, click
  AniketosHEN laden and back out to Home immediately. `host.py` blocks pushes
  during a detected post-boot settle window, refuses conflicting HEN states,
  and never sends util unless the daemon reports `Toolbox online`.
- **HEN status stuck on `stalled` / `failed`.** Check the `[HEN]` lines in the
  `host.py` terminal and the PS5 ports: AniketosHEN live means `9048` + `5055`
  open, nexHEN means `2121` / `3232`. If only `9048` is open, reboot the PS5
  and start cleanly instead of pushing the daemon again.

## Repository layout

```text
host.py                          HTTPS host, beacon receiver, launcher UI backend, HEN push/status (/hen/status)
scripts/fakedns.py               fake DNS server
scripts/dumpserver.py            optional TCP dump receiver (5656)
certs/                           local TLS material (certificate + key)
KERNEL_ROADMAP.md                path from the userland chain to kernel R/W
PHASE1_REPORT.md                 Phase 1 sandbox attack-surface report
PHASE2_PLAN.md                   Phase 2 kernel-vulnerability workstreams
README.md                        project overview and quick start
DEBUG_SETTINGS_14.00.md          14.00 Debug Settings process, evidence, how-to
CODE_EXEC_ELF_14.00.md           14.00 JIT code exec, C payload, ELF64 loader proof
HEN_LOADER_14.00.md              overnight ELF loader, AniketosHEN/elfldr, payload_args
HOMEBREW_LOADER_14.00.md         stable elfldr-v0.28 TCP 9021 loader + payload callbacks
PROBE_RETRY_14.00.md             automates fresh-WebContent retries after probe757 misses
scripts/probe_retry.py           host-log watcher + armed controller-bridge retry helper
easy_hen_server.py               one-command tester server: exploit page + bootstrapper auto-send
EASY_HEN_TESTERS.md              tester steps for the easy server
ANIKETOSHEN_14.00.md             live + source-rebuilt AniketosHEN v0.04w on 14.00
14.10-DEBUG-MENU.md              14.10 Debug Settings, JIT, elfldr loader, AniketosHEN
Tester/README.md                 public remote-tester server guide + capacity + telemetry
Tester/server.py                 public DNS + HTTPS page + HTTP bootstrapper pull server
artifacts/aniketoshen-1400/      source patch, BUILD_INFO, SHA1SUMS, daemon_1400.elf, util_1400.elf
artifacts/nexhen/                nexHEN v1.10 PS5 ELF + SHA256 + license note (UI option currently disabled)
ROADMAP_14.00.md                 visual progress ladder: retail 14.00 → Linux
assets/debug-settings-14.00.png  PS5 14.00 Debug Settings console screenshot
assets/aniketoshen-14.00-home.jpg  AniketosHEN stats overlay live on PS5 14.00 Home
assets/aniketoshen-14.00-toolbox.jpg  ★AniketosHEN Toolbox menu open on PS5 14.00
evidence/14.00-aniketoshen-unpacker.log   patched unpacker prints version on 9021
evidence/14.00-aniketoshen-bootstrapper.log  patched bootstrapper run / private 9020 timeouts
evidence/14.00-aniketoshen-daemon.log     daemon + Toolbox online for SceShellUI pid=60
evidence/14.00-aniketoshen-util.log       AniketosHEN Utilities + ShellUI attached
evidence/14.00-aniketoshen-onion-loader-check.log  private 9020 bind check
evidence/14.00-aniketoshen-rebuilt-reload-1-safe-to-normal.log  source-rebuilt reload 1
evidence/14.00-aniketoshen-rebuilt-reload-2-normal-to-normal.log  source-rebuilt reload 2
evidence/14.00-aniketoshen-rebuilt-reload-3-final-normal-to-normal.log  source-rebuilt reload 3 (final artifact)
evidence/14.00-probe-retry-auto-pid85.log    early automated retry recovery (pid81 -> pid85)
evidence/14.00-probe-retry-auto-pid111.log   beacon excerpt: unassisted retries 102/105/111
evidence/14.00-stable-homebrew-loader-host.log  successful probe757 host run
evidence/14.00-elf-payload-callbacks.log        hello/net payload callback output
evidence/14.00-elfldr-payload-init-host.log  successful probe749 host run
evidence/14.00-hen-loader-milestones.log     selected probe731-749 beacons
evidence/14.00-elf-loader-host.log         successful probe730 host run
evidence/14.00-codeexec-milestones.log     selected probe723-730 beacons
evidence/14.10-debug-settings-host.log    successful 14.10 Debug Settings host run
evidence/14.10-elfloader-host.log         successful 14.10 elfldr loader host run
evidence/14.10-aniketoshen-daemon.log     14.10 AniketosHEN daemon + Toolbox online
evidence/14.10-aniketoshen-util.log       14.10 AniketosHEN Utilities + ShellUI attached
evidence/14.00-debug-settings-physical-host.log  successful probe722 physical-write run
evidence/14.00-debug-settings-host.log           earlier probe714 PTE-remap run
SANDBOX_MAP.md                   Phase 1 sandbox probe details and raw results
document/en/ps5/
  index.html                     User's Guide entry page (selects probe757)
  src/core.js                    logger, version, syscall table
  src/main.js                    start screen (Jailbreak button), bootstrap, firmware selection, HEN chooser UI
  src/poc/payload.js             notification POC plan
  src/poc/payload.probe714.js    earlier 14.00 PTE-remap Debug Settings unlock
  src/poc/payload.probe722.js    14.00 GPU-vmid physical-write Debug Settings unlock
  src/poc/payload.probe723.js … payload.probe730.js  JIT code exec → ELF64 loader proof
  src/poc/payload.probe731.js … payload.probe749.js  overnight loader / AniketosHEN / elfldr
  src/poc/payload.probe750.js … payload.probe757.js  stable elfldr-v0.28 TCP 9021 loader
  src/poc/payload.probe1410.js   14.10 Debug Settings + JIT + elfldr loader (auto-selected on 14.10)
  src/poc/probe757_payload.elf   stock elfldr-v0.28.elf loaded by probe757
  src/poc/hello_thunk.s / .elf   TCP 9021 test payload (HELLO_VIA_THUNK)
  src/poc/net_thunk.s / .elf     TCP 9021 network callback payload
  src/poc/probe728_payload.c     freestanding compiled C homebrew payload source
  src/poc/probe728_payload.bin   218-byte compiled flat payload blob
  src/poc/probe730_payload.elf   346-byte static ELF64 executed by probe730
  src/poc/probe749_payload.elf   real elfldr-1360.elf executed by probe747-749
  src/poc/probe745_payload.elf   real AniketosHEN.elf executed by probe739-745
  src/webkit/arw.js              FontFace UAF and arbitrary read
  src/native/boot.js             stage locator, CFI graph, pivot
  src/native/rop.js              ROP chain builder
  src/native/call.js             native call helper
  src/native/arena.js            stage arena
  src/poc/payload.js             notification POC plan
  src/poc/payload.probe.js       sandbox probe, batch 1
  src/poc/payload.probe2.js      sandbox probe, batch 2
  src/poc/payload.probe3.js      sandbox probe, batch 3
  src/poc/payload.probe4.js      sandbox probe, batch 4
  src/poc/payload.probe5.js      sandbox probe, batch 5 (umtx SHM)
  src/poc/payload.probe6.js      one-call UMTX_OP_SHM template
  src/poc/payload.probe7.js      errno control probe
  src/poc/payload.probe8.js      libkernel stub diagnostic (XOM-limited)
  src/poc/payload.probe9.js      full _umtx_op wrapper probe (needs dump)
  src/firmware/offsets/          per-firmware RVAs
  src/firmware/calibration/      per-firmware heap geometry
tools/                           probe parser and offline probe test
```

## Limitations

- The 14.00 Debug Settings unlock is temporary per boot: the physical write
  survives closing/leaving the User's Guide while the console stays on, but it
  does not survive reboot.
- ELF64 loading handles multi-segment PIE, BSS, `RELATIVE`, `JUMP_SLOT`/NID
  imports, real libc/libkernel imports, chunked 64/256 KB images, and a stable
  stock `elfldr-v0.28` TCP 9021 loader executing standalone ELF payloads.
- **AniketosHEN v0.04w is live on 14.00, rebuilt from source** with native
  14.00 offsets and fixed private `:9020` spawn: a single `bootstrapper.elf`
  send over TCP 9021 auto-spawns daemon, ShellUI Toolbox (pid 60), util, Home
  screen overlay, port 9048; three shutdown/reload cycles completed cleanly in
  normal mode (~6.6–7.0 s). Toolbox/kstuff retesting, reboot persistence and
  Linux boot remain.
- Full jailbreak / Linux boot not achieved.
- 13.60 / 14.10 retain the upstream userland-only chain.

## Security and legal

This is research code. No firmware binaries, dumps, console keys, or Sony code
are included in the repository. `dump/` and `config/` are excluded from version
control.

`certs/localhost.pem` is a self-signed development certificate for the fake
HTTPS host and contains its private key; it is committed so a fresh clone can
serve HTTPS immediately. Treat it as a local development credential, not as a
secret, and regenerate it if you deploy the host anywhere else.

Use this only on hardware you own and are authorised to test.

## Credits

**Special thanks to [Andrew-dll](https://github.com/Andrew-dll)
(`@Andriushkajs`) — original author of the
[galberik-userland](https://github.com/Andrew-dll/galberik-userland) exploit.**
This milestone builds directly on his original userland chain.

**Huge respect and thanks to [mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e)**
for the public PS5 14.00 stale-GPU-PTE / PF_ROUTE KASLR writeup
([gist](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e)) that
gave us the kernel read path, stability suggestions (dual donor free, c2 tail
fallback, unique slot flags), and the one-shot JIT direction.

- [Andrew-dll](https://github.com/Andrew-dll) — original galberik-userland exploit
- [mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e) — public 14.00 stale-GPU-PTE / PF_ROUTE KASLR writeup + stability suggestions + JIT direction
- **[xS3Cx / AniketosHEN](https://github.com/xS3Cx/AniketosHEN)** — **AlexZero** (author/maintainer) and **Andriushka.exe (`negus_fire`)** (co-author/maintainer) — the HEN stack we ported to 14.00. Built on [OnionHEN](https://github.com/aydencharles/onionHEN) (麒麟/0xp0co & contributors), [etaHEN](https://github.com/LightningMods/etaHEN) (LightningMods), and [GoldHEN](https://github.com/GoldHEN/GoldHEN) (SiSTR0)
- [EchoStretch / sleirsgoevy](https://github.com/EchoStretch/kstuff-lite) — kstuff-lite (bundled in AniketosHEN)
- [drakmor](https://github.com/drakmor/ShadowMountPlus) — ShadowMountPlus (bundled in AniketosHEN)
- [astrelsky](https://github.com/astrelsky/libhijacker) — libhijacker (bundled in AniketosHEN)
- [buzzer-re](https://github.com/buzzer-re/NineS) — NineS ShellUI injection (bundled in AniketosHEN)
- [ps5-payload-dev](https://github.com/ps5-payload-dev/elfldr) — elfldr / PS5 Payload SDK (John Törnblom)
- [timytookatimber](https://github.com/timytookatimber) — upstream 14.00 offset fixes and testing
- [5a796d](https://github.com/5a796d) — upstream 14.10 offsets and testing

For the time spent on research.

## License

MIT. See [LICENSE](LICENSE) for the full text.
