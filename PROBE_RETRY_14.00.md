# `probe_retry.py` — hands-free retry after a probe757 tail/candidate miss

**Verified on retail PS5 14.00 — 2026-12-19.**

The 14.00 exploit (`payload.probe757.js`) still has a probabilistic fd-table
tail/tableB reclaim. If an attempt misses, the page shows a failure verdict and
you need a fresh User's Guide WebContent process (`location.reload()` reuses
the stale heap).

[`scripts/probe_retry.py`](scripts/probe_retry.py) automates that retry loop:

- Watches `host.log` for new page/probe activity.
- Leaves an active probe completely alone.
- If the log stalls during an active probe, answers the browser's occasional
  **“stop loading the page?”** prompt with **No** (`Left` → `Cross`).
- Only after a confirmed miss (`P756$` has `verifyOk=0`/`rootFinal=0` followed
  by `VERDICT`) sends **Circle → Cross** to reopen User's Guide in a fresh
  WebContent process.
- Stops as soon as a successful `VERDICT` leaves TCP **9021** open.
- Retries up to `--max` misses (default 20).

## Requirements

- PS5 on **14.00** with the exploit host running (`host.py` or
  `easy_hen_server.py`) and writing **`host.log`** in the repository root.
- A Linux PC that can drive the PS5 controller through the FORGE console bridge
  (`ps5_bridge.py`), with **Chiaki4deck** Remote Play stream active and the
  bridge **armed**:

  ```sh
  python3 ~/Documents/Project-FORGE/FORGE/toolbox/console-bridge/ps5_bridge.py --arm
  ```

  The bridge uses Hyprland, `evdev`/`uinput`, and Pillow; on another PC pass
  `--bridge-dir` or set `PS5_BRIDGE_DIR` to a directory containing a compatible
  `ps5_bridge.py` exposing `press(button, duration_ms)`.
- PS5 reachable over LAN at `--ps5 <ip>` (default `PS5_IP` environment variable
  or `192.168.1.185`).
- Console already on the **User's Guide** failure/log screen, or with a probe
  attempt currently running.

## Usage

```sh
# from the repository root, with host.py / easy_hen_server.py already running
python3 scripts/probe_retry.py --ps5 192.168.1.185
```

Useful options:

```text
--ps5 IP              PS5 LAN IP
--host-log PATH       host log file (default: repository-root host.log)
--bridge-dir PATH     directory containing ps5_bridge.py
--max N               max misses before giving up (default 20)
--attempt-timeout S   per-attempt timeout in seconds (default 120)
--stall-seconds S     active-probe stall threshold before answering No (default 5)
--no-log-timeout S    wait before a Cross nudge for a blocking modal (default 15)
```

Typical console-line output:

```text
[16:30:11] MISS#1 pid=104 leak=none hit=-1 verify=0 root=0
[16:30:11] confirmed miss; retrying via Circle -> Cross
[16:30:41] attempt pid=105 started
[16:30:53] active probe log stalled; answering stop-loading prompt with No (Left + Cross)
[16:31:34] SUCCESS pid=105 leak=c2:p4 9021 open after 0.00s
```

## Verified runs

- Earlier run recovered `pid81` miss on retry `pid85`
  (`hit=4096`, `verifyOk=1`, `rootFinal=1`, TCP 9021 open):
  [`evidence/14.00-probe-retry-auto-pid85.log`](evidence/14.00-probe-retry-auto-pid85.log).
- Subsequent unassisted live runs recovered misses on retries `pid102`,
  `pid105`, and `pid111` without manual controller input:
  [`evidence/14.00-probe-retry-auto-pid111.log`](evidence/14.00-probe-retry-auto-pid111.log).

## If you don't have the FORGE bridge

The script needs only a Python module in `--bridge-dir` that provides:

```python
def press(button: str, duration_ms: int = 100) -> None: ...
```

where `button` is `"cross"`, `"circle"`, or `"left"`. You can drop in your own
`ps5_bridge.py` adapter for another controller automation method.
