# PS5 14.00 — real `elfldr` payload init + kernel R/W `payload_args` (probe731–749)

**Verified on retail PS5 firmware 14.00 — 2026-12-19.**

This is the overnight loader / HEN-bootstrap progression after the minimal ELF64
proof (`probe730`). It goes from a single-segment static ELF to loading the real
8.8 MB `AniketosHEN.elf`, executing real `elfldr` `__crt_start`, and completing
`elfldr` `payload_init` with a **real `payload_args`**, real kernel R/W pipe, and
14.00 runtime offsets.

> **Current position: Stage 9 of 11 in progress** on the
> [roadmap](ROADMAP_14.00.md). `probe749` returned `payloadout=0` from real
> `elfldr` `payload_init` on 14.00. The full AniketosHEN/HEN stack (`main`,
> bootstrapper, elfldr services, ShellUI toolbox) is the next stage.

## Milestones

| Probe | Result | Key evidence |
|---|---|---|
| `probe731` | Multi-segment ELF64 PIE + BSS + `R_X86_64_RELATIVE` relocations | `P731JX` `loads=2`, `rela=2`, `reloc=0x12345679`, `CODEEXEC=1`, `VERDICT 82` |
| `probe732` | Dynamic imports: `PT_DYNAMIC`, `.dynsym`/`.dynstr`, `JUMP_SLOT` GOT resolution | `P732JX` `sym=2`, `res` patched GOT, `CODEEXEC=1`, `VERDICT 85` |
| `probe733` | Multi-page `0x3000` ELF image + dynsym imports | `P733JX` `img=0x3000`, `write=12288/12288`, `CODEEXEC=1`, `VERDICT 86` |
| `probe734` | 64 KB `jitshm` image copied in 4 × 16 KB chunk rounds | `P734JX` `img=0x10000`, `chunksOk=4`, `r=65536`, `CODEEXEC=1`, `VERDICT 97` |
| `probe735` / `probe736` | Real libc / libkernel imports: NID-derived offline 14.00 RVAs; executed `malloc`, `memset`, `memcpy`, `strlen`, `free`, `getpid`, notification | `P736JX` `res=nidtab`, `resCnt=8`, `sym=7`, `mallocOk=1`, `strlenOk=1`, `CODEEXEC=1`, `VERDICT 108` |
| `probe737` | 256 KB image across 16 chunk rounds; 2 `RELATIVE` + 7 `JUMP_SLOT` imports | `P737JX` `img=0x40000`, `chunks=16`, `r=262144`, `CODEEXEC=1`, `VERDICT 109` |
| `probe738` | Synchronous XHR binary fetch: `responseType='arraybuffer'` unsupported, `x-user-defined` text fallback works | `P738JX` `src=xhrtext`, `len=6920`, `VERDICT 120` |
| `probe739` | Real **AniketosHEN.elf** (8,813,968 B) fetched over XHR, parsed 3 `PT_LOAD`, 439 `RELATIVE` + 81 symbol relocations, 78/78 NIDs resolved, mapped into `0x888000` `jitshm` | `P739` `imageOk=1`, final read `8945664/8945664`, `VERDICT 121` |
| `probe740`–`probe744` | Entry-crash diagnosis: RX mapping had to be writable for BSS/global writes (`prot=7` RWX); `sceKernelDlsym` returns `ESRCH` in WebContent; `kpipe=0` makes AniketosHEN fall into its dlsym/`ud2` error epilogue; frame unwind patch | `probe741` stub `0x41414141`; `probe743` dlsym `0x80020003`; `probe744` unwind lesson |
| `probe745` | Real **AniketosHEN.elf `_start`** executed with crafted `payload_args` | `P745JX` `loads=3`, `rela=439`, `sym=81`, `resCnt=78`, `entryOk=1`, payloadout `-14`, `CODEEXEC=1`, `VERDICT 84` |
| `probe747` | Real **`elfldr-1360.elf`** (397,024 B ET_DYN, 3 `PT_LOAD`, entry `0x46b8`, 140 `RELATIVE` + 24 imports) loaded and `_start` executed (with `kpipe=0` → `-14` path) | `P747JX` `loads=3`, `rela=140`, `sym=24`, `resCnt=24`, final read `393216`, `entryOk=1`, `CODEEXEC=1`, `VERDICT 102` |
| `probe748` | Built real `payload_args` with `pipe2` + IPv6 UDP sockets, socket overlap/kpipe lookup via kernel R/W, `kpipe_addr` and `kdata`; entry returned `-78` (`ENOSYS`) because elfldr's runtime firmware switch only knew cases through `0x13600000` | `P748KP` `setup1/2`, pointer chain, `ok=1`; `P748JX step=entry out=-78`, `VERDICT 108` |
| `probe749` | **Real `payload_args` + kernel R/W `elfldr` `payload_init` succeeded on 14.00** | `P749FW` `sdk_ps5_ver=0x14000039`; `P749KP` real pipe/socket/kdata; `P749JX step=entry eax=0 ret=0 out=0 entryOk=1 CODEEXEC=1`; `VERDICT 110` |

Selected successful-run beacons:
[`evidence/14.00-hen-loader-milestones.log`](evidence/14.00-hen-loader-milestones.log).
Full successful `probe749` output:
[`evidence/14.00-elfldr-payload-init-host.log`](evidence/14.00-elfldr-payload-init-host.log).

## probe749 verified detail

Boot: `slide=0x14480000`, `pid=110`, `VERDICT 110`, cleanup `8234`, console
alive.

```text
P749FW ret=0|ptr=0x00000008090db238|raw=0:0x20,4:0x0,8:0x3c13f4bf,12:0x3,
       16:0x14090001,20:0x14000039,24:0x1,28:0x0|ok=1
P749KP step=setup1|pipeRet=0|sockM=8236|sockV=8237|pipe=8234,8235|ok=1
P749KP step=setup2|optM=0|optV=0|ok=1
P749KP step=write|r=0,0,0,0|pipeFile=0xffffb7d871b12400|kdata=0xffffffff95370000|ok=1
P749J2 w1=0|w2=0|hiBefore=0x80000000|hiAfter=0xe0000000|b6f=0xe0|bit61=1|bit62=1|a82=0x40008080|bitsOk=1
P749JX step=map|rx=0x200814000|rw=0x200874000|img=0x60000|copyRounds=8|src=xhrtext|len=397024
       |elfOk=1|eType=3|eEntry=0x46b8|loads=3|pFilesz=0x55a20|rela=140|sym=24|resCnt=24|entry=0x2008186b8
P749JX step=write|...|rounds=8|off=0x60000|ok=1
P749JX step=final|seek=0|r=393216|want=393216|ok=1
P749JX step=rbcheck|imageOk=1|bssEndOk=1|rxWr=8
P749JX step=stub|eax=0x41414141|stubOk=1|kpipe=0xffffb7d871b12400|kdata=0xffffffff95370000
P749JX step=entry|eax=0x0|ret=0x0|outRaw=0x0|out=0|entryOk=1|CODEEXEC=1
P749K ...|readMatch=1|rootFinal=1|verifyOk=1
POC_DONE round=143|rounds=144
VERDICT 110
```

What this proves:

- Raw `syscall 649 dynlib_get_obj_member(2, 8, &ptr)` returned `0`,
  `ptr=0x8090db238`; `Sce_Proc_Param` at `+0x14` held `0x14000039` →
  `0x140000039 & 0xffff0000 = 0x14000000` (firmware 14.00).
- Real kernel R/W setup:
  - `pipe2` fds `8234,8235`;
  - IPv6 UDP sockets `8236,8237`;
  - both `setsockopt` calls returned `0`;
  - canonical chain `p_fd → fd_files → fde → file → so_pcb → inp6` worked;
  - all four overlap writes returned `0`;
  - `kpipe_addr=0xffffb7d871b12400`, `kdata=0xffffffff95370000`;
  - `sys_dynlib_dlsym = libk+0x1ba50` (`getpid`, whose `+0xa` is the raw
    `syscall` instruction, matching `__crt_syscall_init`).
- `elfldr-1360.elf` runtime 14.00 compatibility patch:
  - NOP the 13.60 `jne` at `0x69fd..0x6a02` so 14.x falls through that branch;
  - `TEXT_BASE -0xce0000`, `ALLPROC +0x28d9ea0`,
    `SECURITY_FLAGS +0xda4064`, `ROOTVNODE +0x315b510`,
    `BUS_DATA_DEVICES +0x20a8878`;
  - `VMSPACE` offsets `0x1d0` / `0x2e8` already match.
- Real `elfldr` `__crt_start` → `payload_init` completed and returned `0`:
  verifies `kernel_overlap_sockets` / kpipe lookup, `__crt_syscall_init`,
  `__kernel_init` with 14.00 offsets, `__klog_init`, `__isthreaded`,
  `__patch_init`, `__rtld_init`.

## How to run it

`document/en/ps5/index.html` is set to:

```js
window.POC_SCRIPT = 'payload.probe749.js';
```

Host side is unchanged from the main README (`host.py` + fake DNS + HTTPS).
Console side: open User's Guide, wait for `P749JX step=entry eax=0x0 ... out=0 |
entryOk=1 | CODEEXEC=1`, `P749K ... verifyOk=1`, `P749$ ... cleanup=8234`, and
`VERDICT <pid>`.

**Retries still apply:** the fd-table tail / tableB reclaim is probabilistic
(`P749F ready=0`, `leak=none`, or `hit=-1`). Close and reopen User's Guide for a
fresh WebContent process and retry; avoid `location.reload()`; power-cycle
between stubborn runs if needed.

## Files

| Path | Purpose |
|---|---|
| `document/en/ps5/src/poc/payload.probe731.js` … `payload.probe749.js` | overnight loader / HEN probes (`probe749` active) |
| `document/en/ps5/src/poc/probe731_payload.*` … `probe738_payload.*` | small test ELF/C payloads (PIE, relocations, imports, chunked image) |
| `document/en/ps5/src/poc/probe745_payload.elf` | real AniketosHEN.elf (8.8 MB) |
| `document/en/ps5/src/poc/probe749_payload.elf` + `.c` | real `elfldr-1360.elf` + loader C source |
| `document/en/ps5/index.html` | selects `payload.probe749.js` |
| `evidence/14.00-hen-loader-milestones.log` | selected successful beacons probe731–749 |
| `evidence/14.00-elfldr-payload-init-host.log` | full successful `probe749` host log |

## Caveats / next steps

- `probe749` stops after `elfldr` `payload_init` returns `0` (the epilogue is
  redirected at `0x47ec → jmp 0x49b8` so `__crt_start` returns before `main`).
  It is not yet a full HEN stack boot.
- `AniketosHEN.elf` appears to use the same 13.60-era runtime offset switch, so
  it will also need a 14.00 runtime compatibility patch (or newer SDK build) to
  run on 14.00.
- Debug Settings physical write remains per-boot; no reboot persistence yet.
- Linux boot on 14.00 still needs the hypervisor/bootloader path.

## Credits

**Huge thanks to [Andrew-dll](https://github.com/Andrew-dll) (`@Andriushkajs`)**
for the original [galberik-userland](https://github.com/Andrew-dll/galberik-userland)
exploit and to
[mja00](https://gist.github.com/mja00/f9c4c2d551e1d85cdaff38d8aad3a76e) for the
public stale-GPU-PTE / PF_ROUTE KASLR writeup and JIT direction.

Real `AniketosHEN.elf` and `elfldr-1360.elf` are from the
[xS3Cx/AniketosHEN](https://github.com/xS3Cx/AniketosHEN) project (reference
payload stack; upstream firmware support currently tops out at 13.60).
