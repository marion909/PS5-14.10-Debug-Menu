# kstuff-ng (PS5 payload, sent before AniketosHEN)

- File: `kstuff_14-23_felix.elf` (1,914,696 bytes)
- SHA-256: `50b455d9ed0506b7f87fb4c1d25994fc63cf21d9c2ff9d130d3e7a4db22e9903`
- Upstream: https://github.com/Fenix46/kstuff-ng-14.23
  (PS5 14.23 kstuff-ng no-TF, history from `mja00/kstuff-ng` `feat/14.00-no-tf`
  + 14.23 fixes/diagnostics; also based on
  https://github.com/EchoStretch/kstuff-ng)
- License: GNU General Public License v3.0 (see upstream repository)

`host.py` sends this ELF to the console's `socksrv` (TCP 9021) **before**
`AniketosHEN`'s `daemon_1400.elf`. kstuff-ng stays resident and logs via klog,
so the host keeps the TCP connection open, waits a short settle window
(`PS5_KSTUFF_SETTLE`, default 12 s) and only then pushes AniketosHEN.
Source code is available at the upstream repositories above.
