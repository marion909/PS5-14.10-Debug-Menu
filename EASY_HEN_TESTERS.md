# PS5 14.00 EASY HEN SERVER — tester steps

**Goal:** go from a stock PS5 on firmware **14.00** to a live **AniketosHEN
Toolbox + Home overlay** with one server command and one PS5 screen.

> This is the first tester build. It still uses a small local server to serve
> the User's Guide exploit page and auto-send the bootstrapper over TCP 9021.
> No YouTube, no PC-side Python steps for the tester, and no manual payload
> sending.

## On the host laptop (once per test session)

1. Connect the laptop to the same LAN as the test PS5 (or make the laptop
   reachable from the tester — see remote note below).
2. From the repository root:

   ```sh
   sudo python3 easy_hen_server.py --ip <LAPTOP_LAN_IP>
   ```

   Example: `sudo python3 easy_hen_server.py --ip 192.168.1.50`
   (Find the laptop IP with `ip addr` / `ifconfig`; `host.py`'s auto-detect is
   used if `--ip` is omitted.)

3. Allow **UDP 53** and **TCP 443** through the laptop firewall.

The server prints the exact PS5 instructions and logs each stage:
`EXPLOIT OK` → sending bootstrapper → `boot step: done` → `HEN READY`.

## On the PS5 (14.00)

1. **Settings → Network → Settings → Set Up Internet Connection**
2. Select the active network → **Options** → **Advanced Settings**
3. Set **DNS Settings** to **Manual**
   - **Primary DNS:** the laptop IP printed by the server (e.g. `192.168.1.50`)
   - **Secondary DNS:** leave blank
4. Save and go back to **Home**.
5. Open **User's Guide** (from the Guide & Tips card — the same entry used in
   earlier 14.00 tests).
6. Keep the page open. The server automatically runs `probe757` and sends the
   rebuilt `bootstrapper.elf` when the exploit succeeds.
7. Wait about **20–30 seconds**. The AniketosHEN stats overlay and Toolbox
   should appear on Home.
8. If it does not load, close User’s Guide and open it again once; the server
   will log `exploit missed` and retry cleanly on the next page load.

For an automated retry loop on a PC with a controller bridge, see
[`PROBE_RETRY_14.00.md`](PROBE_RETRY_14.00.md) and run
`python3 scripts/probe_retry.py --ps5 <PS5_IP>`.

For a public server that remote testers can use with only one DNS setting, see
[`Tester/README.md`](Tester/README.md).

After testing, set DNS back to **Automatic** if you want normal internet/PSN
resolution again.

## What "success" looks like

On the server terminal:

```text
EXPLOIT OK on 192.168.1.185 (pid=60) — sending bootstrapper...
sending bootstrapper (46488536 bytes, sha256 ...) to 192.168.1.185:9021
boot | ... [AniketosHEN] info: boot step: util
boot | ... [AniketosHEN] info: boot step: daemon
boot | ... [AniketosHEN] info: boot step: toolbox wait
boot | ... [AniketosHEN] info: boot step: done
HEN READY on 192.168.1.185 (9048 open)
```

On the PS5: Home-screen stats overlay (firmware 14.00), HEN button menu, and
Toolbox are live. A per-console log is also saved under `logs/`.

## Remote testers (not on the laptop's LAN)

The console must reach the laptop, and the laptop must reach the console's
TCP 9021 to auto-send the bootstrapper:

- Laptop side: forward **UDP 53** and **TCP 443** from the router to the laptop,
  and pass the public address: `sudo python3 easy_hen_server.py --ip <PUBLIC_IP>`.
- Tester side: forward **TCP 9021** on their router to their PS5's LAN IP, or
  put the PS5 and server on the same VPN/LAN.
- If TCP 9021 cannot be reached inbound from your server, the current server
  cannot auto-send; the next build will read the bootstrapper from console
  storage so no inbound connection is needed.

## Options

```sh
sudo python3 easy_hen_server.py --help
  --ip <IP>          A record returned for manuals.playstation.net
  --no-dns           serve HTTPS only (already have DNS pointing at you)
  --no-autosend      do not send bootstrapper; send manually over 9021
  --bootstrapper P   path to bootstrapper.elf
  --verbose          print every beacon and HTTP request
```
