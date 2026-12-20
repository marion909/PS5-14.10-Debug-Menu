# Stable homebrew ELF loader on PS5 14.00 — stock `elfldr` v0.28 + TCP 9021

**Verified on retail PS5 firmware 14.00 — 2026-12-19.**

`payload.probe757.js` loads stock **`elfldr-v0.28.elf`** (394,568 bytes) and
boots the real **outer `elfldr` main → bootstrap → separate `socksrv` process**
chain on 14.00. After the exploit finishes (`VERDICT 124`), `socksrv` stays
alive and keeps **TCP 9021** open. Real standalone ELF payloads were sent to
port 9021 and executed on the PS5 — including a TCP callback back to the PC.

> **Current position: Stage 10 of 11 (in progress).** The stable homebrew ELF
> loader works and standalone ELF payloads execute on 14.00. The full
> AniketosHEN/HEN stack (`kstuff`/daemon/ShellUI Toolbox) and reboot
> persistence / Linux boot remain next.

## Why stock `elfldr` v0.28

- Native 14.00 kernel offsets.
- v0.27/28 `elfldr_spawn`: `pt_breakat(libkernel+15)` and eboot `main_offset=63`,
  so the proper outer main → bootstrap in `SceRedisServer` → spawn separate
  `socksrv` process path works.
- `probe757` keeps the `probe756` kernel/JIT exploit tags (`P756*`) and patches
  only the `payload_init` return skip (`0x2f5 → 0x311`) plus rbcheck offsets.

Earlier attempts (`probe750`–`756`) found and fixed the 13.60-era issues:

| Probe | Finding |
|---|---|
| `probe750` | Removing the `0x47ec` skip lets real `elfldr` `payload_run`/`main` run; outer main's `elfldr_exec(bootstrap_elf into SceRedisServer)` succeeds, but embedded bootstrap/socksrv still had 13.60-era runtime switch |
| `probe751` | Patched embedded bootstrap and nested socksrv 14.00 runtime offsets in outer image (`bootstrap` base `0x20000`, `socksrv` base `0x40000`); bootstrap main reached |
| `probe752` | Redirected bootstrap/socksrv `printf`/`puts` sites to local `notify` for on-screen diagnostics |
| `probe753` | Redirected spawned child error path to notify to expose any failed spawn step |
| `probe754` | Fixed `elfldr_spawn` hardcoded eboot `main_offset` 58 → 63 (`0x3f`) for 14.00 |
| `probe755` | Proved `socksrv` runtime works directly in SceRedisServer (toast `Socket server was compiled at Aug 3 2026 01:09:53`), but no listener yet |
| `probe756` | Bypassed socksrv kill-loop; `Serving ELF loader on 192.168.1.185:9021` appeared and port 9021 opened, but direct SceRedisServer hijack triggered watchdog/system error and closed it |
| `probe757` | **Stock `elfldr-v0.28.elf` + proper separate `socksrv` spawn → stable TCP 9021 listener after `VERDICT 124`** |

## probe757 verified result

- Attempt 8, `pid=124`, `slide=0x8830000`, `VERDICT 124`, console alive.
- Priming: c2 tail `p226`, candidate `hit=14`, `tailOk/verifyOk/rootFinal=1`,
  cleanup `8234`.
- Real payload chain:
  - `P756FW`: raw syscall 649 → `sdk_ps5_ver=0x14000039` (14.00)
  - `P756KP`: real `pipe2` + IPv6 UDP sockets + kernel overlap/kpipe lookup +
    `kdata=0xffffffff89720000`
  - `P756JX step=map`: `src=xhrtext`, `len=394568`, `elfOk=1`, `loads=3`,
    `pFilesz=0x56b7c`, `rela=140`, `sym=24`, `resCnt=24`, `entry=rx`
  - `P756JX step=entry`: `eax=0x0|ret=0x0|outRaw=0x0|out=0|entryOk=1|CODEEXEC=1`
  - `P756K ...|readMatch=1|rootFinal=1|verifyOk=1`
  - `VERDICT 124`
- After the probe returned, `socksrv` kept **TCP 9021 open in its own process**;
  sending bad magic returned:

```text
[elfldr.elf] Unknown payload format
\r\0
```

Full host run:
[`evidence/14.00-stable-homebrew-loader-host.log`](evidence/14.00-stable-homebrew-loader-host.log).

## Running a payload on 14.00

1. Run the host + User's Guide exploit with `probe757` active
   (`window.POC_SCRIPT = 'payload.probe757.js'` in `document/en/ps5/index.html`).
2. Wait for `VERDICT 124` (or the current `VERDICT <pid>`).
3. Connect to the console on **TCP 9021** and send an ELF payload.
4. The loader runs it in the `socksrv` process on 14.00.

### Two tested payloads

- **`hello_thunk.elf`** (4,170 bytes, source `hello_thunk.s`): writes
  `HELLO_VIA_THUNK\n` to stdout and exits. Host received:

```text
RECV b'HELLO_VIA_THUNK\n'
EOF after 0.04
```

- **`net_thunk.elf`** (4,255 bytes, source `net_thunk.s`): opens an IPv6 UDP
  socket, connects to PC `192.168.1.33:1234`, and sends
  `NET_PAYLOAD_OK_FROM_PS5\n`. Host accepted:

```text
ACCEPT ('192.168.1.185', 53231)
RECV b'NET_PAYLOAD_OK_FROM_PS5\n'
```

Evidence: [`evidence/14.00-elf-payload-callbacks.log`](evidence/14.00-elf-payload-callbacks.log).

### Important 14.00 payload syscall lesson

Inline `syscall` stalled in the tested minimal ET_DYN payloads. Use the
`payload_args` thunk instead, matching the SDK `__crt_syscall`:

```asm
mov (%rdi), %r12       ; payload_args->sys_dynlib_dlsym = libkernel getpid
add $0xa, %r12         ; +0xa lands on the raw syscall instruction
; set rax=syscall_id, rdi/rsi/rdx..., then:
call *%r12
```

`libkernel_web` `getpid` RVA is `0x1ba50` and its `+0xa` is the raw `syscall`.

> Host firewall note: on this PC UFW default input policy is DROP; TCP **1234**
> and **443** are allowed, while 19000 was blocked. Use 1234 or 443 for
> PS5 → PC payload callbacks.

## Files

| Path | Purpose |
|---|---|
| `document/en/ps5/src/poc/payload.probe750.js` … `payload.probe757.js` | debug/build progression and final probe757 loader (keeps `P756*` tags) |
| `document/en/ps5/src/poc/probe757_payload.elf` | stock `elfldr-v0.28.elf` loaded over XHR |
| `document/en/ps5/src/poc/probe750_payload.*` … `probe756_payload.*` | earlier elfldr build artifacts |
| `document/en/ps5/src/poc/hello_thunk.s` / `.elf` | TCP 9021 hello payload using `payload_args` syscall thunk |
| `document/en/ps5/src/poc/net_thunk.s` / `.elf` | TCP 9021 payload callback to PC |
| `document/en/ps5/index.html` | selects `payload.probe757.js` |
| `evidence/14.00-stable-homebrew-loader-host.log` | full successful probe757 host run |
| `evidence/14.00-elf-payload-callbacks.log` | hello/net payload callback output |

## Caveats / next steps

- This is a **stable userland ELF loader + payload runner** for the current
  boot/process lifetime — not reboot-persistent yet.
- Full AniketosHEN/HEN stack (`bootstrapper` → private loader on 9020 →
  `kstuff`/`ShadowMountPlus`/daemon/ShellUI Toolbox) is still next.
- Linux boot on 14.00 still requires the hypervisor/bootloader path.
- The tail/tableB reclaim remains probabilistic; retries use fresh User's Guide
  WebContent and hard power-cycle between stubborn runs.

## Credits

**Huge thanks to [Andrew-dll](https://github.com/Andrew-dll) (`@Andriushkajs`)**
for the original [galberik-userland](https://github.com/Andrew-dll/galberik-userland)
exploit, to
[mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e) for the
public stale-GPU-PTE / PF_ROUTE KASLR writeup and JIT direction, and to the
[ps5-payload-elfldr](https://github.com/ps5-payload-dev/elfldr) project / stock
`elfldr-v0.28.elf`, plus [xS3Cx/AniketosHEN](https://github.com/xS3Cx/AniketosHEN)
for the reference HEN payload stack.
