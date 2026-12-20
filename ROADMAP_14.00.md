# PS5 14.00 progress ladder — retail stable to full jailbroken Linux

**Current position: Stage 10 of 11 — in progress. Source-rebuilt AniketosHEN v0.04w is LIVE on PS5 14.00: a single TCP 9021 `bootstrapper.elf` send auto-spawns the rebuilt private `:9020` loader + daemon + ShellUI Toolbox (pid 60) + util + Home screen stats overlay; 3 clean shutdown/reload cycles completed, ports 9021/9048 open. Toolbox/kstuff retesting and reboot persistence next.**

Legend: ✅ verified on retail PS5 14.00 · 🟡 partial / proof only · ⬜ remaining

## Visual ladder

```text
RETAIL STABLE 14.00
  │
  ├─ ✅ 1. Retail baseline (no exploit, stock 14.00)
  │
  ├─ ✅ 2. WebKit userland entry (CSSFontFace UAF → ARW + ROP + syscalls)
  │
  ├─ ✅ 3. Kernel read/write (stale GPU PTE + forged fds → root + cap62)
  │
  ├─ ✅ 4. Debug Settings unlocked (GPU-vmid physical write to LOAD2 flags)
  │
  ├─ ✅ 5. Unsigned JIT code execution + compiled C payload (jitshm)
  │
  ├─ ✅ 6. Minimal ELF64 loader (parse header/PT_LOAD → jump to e_entry)
  │
  ├─ ✅ 7. Full ELF64 loading features (PIE, BSS, RELATIVE, JUMP_SLOT/NID,
  │       real libc/libkernel imports, multi-page 64KB/256KB image copy)
  │
  ├─ ✅ 8. Real AniketosHEN.elf + elfldr load + relocate + _start entry
  │        proofs (8.8 MB HEN / 397 KB elfldr; entry returned -14 with kpipe=0)
  │
  ├─ ✅ 9. Real payload_args + kernel R/W elfldr payload_init (probe749)
  │        → stable stock elfldr-v0.28 TCP 9021 loader + payload runner (probe757)
  │
  ├─ ✅ 10. AniketosHEN v0.04w SOURCE-REBUILT LIVE on 14.00: single TCP 9021
  │         bootstrapper send auto-spawns rebuilt private :9020 loader →
  │         daemon + ShellUI Toolbox + util + Home overlay; 3 clean reloads
  │         (ports 9021/9048 open)
  │
  ├─ 🟡 10b. Toolbox/kstuff retesting + reboot persistence next
  │
  └─ ⬜ 11. Linux boot on 14.00 (hypervisor/bootloader path + kernel/drivers)
```

## Status table

| # | Stage | What it unlocks | Status | Evidence / probes | Remaining gap |
|---:|---|---|---|---|---|
| 1 | Retail stable 14.00 | Stock PS5 baseline | ✅ | Firmware 14.00 | None (starting point) |
| 2 | WebKit userland entry | Userland arbitrary read, CFI-valid callback, ROP + arbitrary syscalls from sandboxed WebContent (uid 1) | ✅ | Galberik `CSSFontFace` UAF; `payload.probe722.js`/`probe730.js`; `VERDICT` series | Still uid 1 userland only |
| 3 | Kernel read/write + root | Arbitrary kernel R/W through stale GPU PTE + forged file descriptors; KASLR slide; uid/euid/gid/egid 0 + cap62 | ✅ | `probe690`, `probe722` (`P722H rootOk=1`), `P722$` | Temporary per boot; root is process-local |
| 4 | Debug Settings | Physical write to protected kernel `LOAD2` `security_flags` page via GPU `vmid` 8 KB leaf + GPU DMA | ✅ | `probe714` PTE-remap → `probe722` true physical write; `P722G2 match=1`, `P722$ gpuDirect=1` | Survives Guide exit; resets on reboot |
| 5 | Unsigned JIT code execution + C payload | `jitshm` RX/RW mappings; shellcode, libkernel calls, notification; compiled freestanding C payload | ✅ | `probe723` first exec (`eax=0x41414141`); `probe725`–`probe727`; `probe728` compiled C returns `"HOME"` | Still runs inside WebContent sandbox |
| 6 | Minimal ELF64 loader | Parse ELF64 header + `PT_LOAD`, copy static ELF into `jitshm`, call `rx + (e_entry - p_vaddr)` | ✅ | `probe730`: 346-byte static ELF64, `e_entry=0x90`, `elfOk=1`, `CODEEXEC=1`, `VERDICT 134` | Single static RX `PT_LOAD` only |
| 7 | Full ELF64 loading features | Multi-segment PIE, BSS zeroing, `RELATIVE` relocations, `JUMP_SLOT`/NID imports, real libc/libkernel calls (`malloc`, `memset`, `memcpy`, `strlen`, `free`, `getpid`, notification), multi-page/64 KB/256 KB images via XHR/chunked copy | ✅ | `probe731` PIE+RELATIVE; `probe732` JMP_SLOT; `probe733` 0x3000 image; `probe734` 64 KB/4 chunks; `probe736` real imports; `probe737` 256 KB/16 chunks; `probe738` XHR fetch | Still a self-contained loader proof; no full runtime/process setup yet |
| 8 | Real AniketosHEN / `elfldr` ELF load + `_start` entry proof | Fetch real 8,813,968-byte `AniketosHEN.elf` (3 `PT_LOAD`, 439 `RELATIVE` + 81 symbol relocations, 78/78 NIDs) and real 397,024-byte `elfldr-1360.elf` (3 `PT_LOAD`, 140 `RELATIVE` + 24 imports); map into RWX `jitshm` and execute `_start` | ✅ entry proof / 🟡 full boot | `probe739` load+relocate; `probe740`–`probe744` crash diagnosis; `probe745` AniketosHEN entry (`loads=3`, `rela=439`, `sym=81`, `resCnt=78`, `entryOk=1`, `CODEEXEC=1`, `VERDICT 84`); `probe747` real `elfldr` entry (`loads=3`, `rela=140`, `sym=24`, `entryOk=1`, `CODEEXEC=1`, `VERDICT 102`) | `kpipe_addr`/`kdata_base_addr` were zero → both took `-14` path and needed diagnostic epilogue patches to return cleanly. Not the full HEN stack yet. |
| 9 | Real `payload_args` + kernel R/W `elfldr` init → stable TCP 9021 loader | Real pipe2/socket kernel R/W (`kpipe_addr`, `kdata`), firmware query, 14.00 runtime-offset patch, real `elfldr` `__crt_start` → `payload_init`; then stock `elfldr-v0.28` outer main → bootstrap → separate `socksrv` process with stable TCP 9021 after verdict | ✅ | `probe749`: `P749FW` `sdk_ps5_ver=0x14000039`, `P749KP` real kernel R/W, `P749JX step=entry eax=0 ret=0 out=0 entryOk=1 CODEEXEC=1`, `VERDICT 110`. `probe757`: `P756JX step=entry out=0 entryOk=1 CODEEXEC=1`, `VERDICT 124`, TCP 9021 stays open; `hello_thunk.elf` → `HELLO_VIA_THUNK\n`, `net_thunk.elf` → `NET_PAYLOAD_OK_FROM_PS5\n` callback | Full AniketosHEN/HEN/ShellUI stack and reboot persistence still next |
| 10 | Source-rebuilt AniketosHEN v0.04w live on 14.00 | Rebuilt from `xS3Cx/AniketosHEN` `029bca4d` + `AniketosHEN-source-1400.patch` with local 14.00 PS5 SDK: 14.00–14.23 libhijacker offsets, `kKstuffMaxFirmware=0x14230000`, stock v0.28 private-loader spawn; single TCP 9021 `bootstrapper.elf` auto-spawns util + daemon + ShellUI Toolbox (pid 60) + Home overlay; 3 clean shutdown/reload cycles, 9048 open | ✅ live / 🟡 retest + persistence next | `ANIKETOSHEN_14.00.md`; `artifacts/aniketoshen-1400/` (patch, `BUILD_INFO.md`, `SHA1SUMS`; rebuilt ELFs in release); `evidence/14.00-aniketoshen-rebuilt-reload-{1,2,3}-*.log` (`boot step: util` → `daemon` → `toolbox wait` → `done` in 6.6–7.0 s, normal mode, no timeouts); earlier live logs/screenshots for daemon/util/overlay | Toolbox subpages, Connect from PC, Payload Manager, kstuff retest; reboot persistence |
| 11 | Linux boot on 14.00 | Custom bootloader/hypervisor path + Linux kernel + initramfs + drivers on retail 14.00 | ⬜ final goal | Future work | Hypervisor/boot path not solved on 14.xx; requires kernel + low-level boot chain |

## Mermaid view

```mermaid
flowchart TB
    S1["1 · Retail stable 14.00"]:::done
    S2["2 · WebKit userland entry<br/>UAF → ARW → ROP/syscalls"]:::done
    S3["3 · Kernel R/W + root<br/>stale GPU PTE + cap62"]:::done
    S4["4 · Debug Settings<br/>GPU-vmid physical write"]:::done
    S5["5 · JIT code exec + C payload<br/>jitshm RX/RW"]:::done
    S6["6 · Minimal ELF64 loader<br/>probe730"]:::done
    S7["7 · Full ELF64 features<br/>PIE · RELATIVE · JUMP_SLOT/NID · 256 KB"]:::done
    S8["8 · Real AniketosHEN + elfldr load + _start<br/>probe745/747 · entry proof (-14 path)"]:::partial
    S9["9 · Real payload_args + kernel R/W elfldr init<br/>probe749 → stable elfldr-v0.28 TCP 9021 loader (probe757)"]:::done
    S10["10 · AniketosHEN v0.04w SOURCE-REBUILT LIVE<br/>single-send bootstrapper · rebuilt :9020 · daemon/Toolbox/util/Home · 3 reloads"]:::done
    S10B["10b · Retest + persistence next<br/>Toolbox/kstuff · reboot persistence"]:::partial
    S11["11 · Linux boot on 14.00<br/>HV/bootloader + kernel + drivers"]:::todo

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S9 --> S10 --> S10B --> S11

    classDef done fill:#1f883d,stroke:#1f883d,color:#ffffff;
    classDef partial fill:#d29922,stroke:#d29922,color:#ffffff;
    classDef todo fill:#6e7781,stroke:#6e7781,color:#ffffff;
```

## Caveats

- **Not a full jailbreak or Linux yet.** Stage 10 milestone is achieved:
  AniketosHEN v0.04w is rebuilt from source for 14.00 and live with daemon,
  ShellUI Toolbox, util and Home screen stats overlay. A single `bootstrapper.elf`
  send over external socksrv TCP 9021 auto-spawns the rebuilt private `:9020`
  loader and full stack; three shutdown/reload cycles reached normal mode cleanly
  (~6.6–7.0 s, no timeouts/panic). Toolbox/kstuff retesting, reboot persistence
  and Linux boot are next.
- The Debug Settings physical write is **temporary per boot** (survives Guide
  exit/close while powered on; resets on reboot).
- The loader supports ELF64 PIE, multiple segments, BSS, RELATIVE and
  JUMP_SLOT/NID imports for self-contained payloads; full runtime/libc process
  setup is still ahead.
- Full Linux on 14.00 still needs the low-level boot/hypervisor path in addition
  to the jailbroken 14.00 process.

## Evidence & links

- [Debug Settings physical write](DEBUG_SETTINGS_14.00.md)
- [JIT code execution + compiled C + ELF64 loader proof](CODE_EXEC_ELF_14.00.md)
- [HEN / elfldr loader + real payload_args (probe731–749)](HEN_LOADER_14.00.md)
- [Stable elfldr-v0.28 TCP 9021 homebrew loader + payload callbacks](HOMEBREW_LOADER_14.00.md)
- [AniketosHEN v0.04w live + source-rebuilt on PS5 14.00 + artifacts](ANIKETOSHEN_14.00.md)
- Latest repo: https://github.com/MotoSquid/PS5-14.00-Debug-Menu
