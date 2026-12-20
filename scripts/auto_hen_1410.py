#!/usr/bin/env python3
"""Watch a PS5 14.10 host log and auto-send AniketosHEN over TCP 9021.

What it automates:
- Tails the host.py log (PS5 14.10 probe1410 beacons) while you retry the
  exploit from the PS5.
- Detects a finished attempt (`VERDICT <pid>`) and checks whether TCP 9021 is
  open on the console (auto-discovers the PS5 on the local /24 if --ps5 is
  omitted).
- On success: sends `daemon_1400.elf` over a persistent TCP 9021 connection
  (keeps the socket open and streams its stdout/stderr), waits for
  "Toolbox online" and/or TCP 9048, then sends `util_1400.elf` over a second
  persistent TCP 9021 connection and keeps streaming its logs too.
- Verifies TCP 9021 + 9048 and reports HEN READY.
- Continues streaming both logs until stopped (Ctrl-C / SIGTERM) or EOF.

On a miss (`P1410F ok=0`, `ready=0`, `hit=-1`) the script prints a clear retry
instruction and keeps watching for the next attempt. Fresh-WebContent retry
(close/reopen User's Guide) still needs controller input; if you have a module
exposing `press(button, duration_ms)` pass `--bridge-dir DIR` (same convention
as scripts/probe_retry.py) to automate Circle -> Cross after a miss.

Usage:
    python3 scripts/auto_hen_1410.py --host-log /path/to/host.log
    python3 scripts/auto_hen_1410.py --host-log host.log --ps5 192.168.0.50
"""

import argparse
import concurrent.futures
import hashlib
import os
import pathlib
import re
import signal
import socket
import sys
import threading
import time
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_DAEMON = ROOT / "artifacts" / "aniketoshen-1400" / "daemon_1400.elf"
DEFAULT_UTIL = ROOT / "artifacts" / "aniketoshen-1400" / "util_1400.elf"
DEFAULT_LOGS_DIR = ROOT / "logs"
KNOWN_SHA256 = {
    "daemon_1400.elf": "fba300dc6120e0e1b7f0ef5f5e69c5675e05301efda7d7843fcc6b10c2b64e98",
    "util_1400.elf": "7c74461ffccef0032afa1f02dfbac4b8d365914edfa5c775055e4362c9371866",
}

PRINT_LOCK = threading.Lock()
LOG_FP = None


def now():
    return time.strftime("%H:%M:%S")


def log(msg):
    line = "[%s] %s" % (now(), msg)
    with PRINT_LOCK:
        print(line, flush=True)
        if LOG_FP is not None:
            try:
                LOG_FP.write(line + "\n")
                LOG_FP.flush()
            except OSError:
                pass


def local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "192.168.0.17"
    finally:
        sock.close()


def port_open(ip, port, timeout=0.5):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        return sock.connect_ex((ip, port)) == 0
    except OSError:
        return False
    finally:
        sock.close()


def scan_for_port(port, timeout=0.15, workers=128):
    """Scan the local /24 for hosts with `port` open. Returns sorted IPs."""
    lip = local_ip()
    prefix = lip.rsplit(".", 1)[0]
    hosts = ["%s.%d" % (prefix, i) for i in range(1, 255) if "%s.%d" % (prefix, i) != lip]

    def probe(host):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            if sock.connect_ex((host, port)) == 0:
                return host
        finally:
            sock.close()
        return None

    found = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(probe, hosts):
            if res:
                found.append(res)
    return sorted(found)


def find_ps5(explicit_ip, port=9021, wait_s=12.0):
    """Find the PS5 IP via --ps5 or by scanning for open TCP `port`."""
    if explicit_ip:
        deadline = time.time() + wait_s
        while time.time() < deadline:
            if port_open(explicit_ip, port, 0.5):
                return explicit_ip
            time.sleep(0.3)
        return None
    deadline = time.time() + wait_s
    while time.time() < deadline:
        for host in scan_for_port(port):
            if port_open(host, port, 0.5):
                return host
        if time.time() >= deadline:
            break
        time.sleep(0.4)
    return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class Streamer:
    """Persistent TCP 9021 connection streaming stdout/stderr lines."""

    def __init__(self, ip, elf_path, label, markers=None):
        self.ip = ip
        self.elf_path = pathlib.Path(elf_path)
        self.label = label
        self.markers = markers or {}  # substring -> threading.Event
        self.sock = None
        self.closed = threading.Event()
        self.thread = None
        self.buf = b""

    def start(self):
        data = self.elf_path.read_bytes()
        self.sock = socket.create_connection((self.ip, 9021), timeout=10.0)
        self.sock.settimeout(180.0)
        log("sending %s (%d bytes, sha256 %s) to %s:9021" % (
            self.elf_path.name, len(data), hashlib.sha256(data).hexdigest()[:16], self.ip))
        t0 = time.time()
        self.sock.sendall(data)
        log("SENT %s %d bytes in %.2f s; keeping TCP 9021 socket open for logs" % (
            self.label, len(data), time.time() - t0))
        try:
            self.sock.shutdown(socket.SHUT_WR)  # EOF for the loader, read side stays open
        except OSError:
            pass
        self.thread = threading.Thread(target=self._reader, name="recv-" + self.label,
                                       daemon=True)
        self.thread.start()

    def _on_line(self, line):
        log("%s| %s" % (self.label, line))
        for needle, ev in self.markers.items():
            if needle in line:
                ev.set()

    def _reader(self):
        self.sock.settimeout(1.0)
        try:
            while not self.closed.is_set():
                try:
                    chunk = self.sock.recv(4096)
                except socket.timeout:
                    continue
                except OSError as exc:
                    if not self.closed.is_set():
                        log("%s| recv error: %r" % (self.label, exc))
                    break
                if not chunk:
                    log("%s| socket closed by console" % self.label)
                    break
                self.buf += chunk
                while b"\n" in self.buf:
                    raw, self.buf = self.buf.split(b"\n", 1)
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    if line:
                        self._on_line(line)
            if self.buf.strip() and not self.closed.is_set():
                self._on_line(self.buf.decode("utf-8", "replace").strip())
        finally:
            self.closed.set()

    def close(self):
        self.closed.set()
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass


def wait_event(ev, timeout, streamer, what):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if ev.wait(0.2):
            return True
        if streamer.closed.is_set() and not ev.is_set():
            # Give the reader a final moment to process trailing lines.
            if ev.wait(0.3):
                return True
            log("%s socket closed before (%s)" % (streamer.label, what))
            return False
    log("timeout waiting for %s on %s socket" % (what, streamer.label))
    return False


def wait_daemon_ready(ip, streamer, toolbox_ev, timeout=120.0):
    deadline = time.time() + timeout
    toolbox_seen = False
    p9048_seen = False
    while time.time() < deadline:
        if toolbox_ev.is_set():
            toolbox_seen = True
        if port_open(ip, 9048, 0.4):
            if not p9048_seen:
                log("port 9048 is OPEN on %s" % ip)
                p9048_seen = True
        if toolbox_seen and p9048_seen:
            return True
        if toolbox_seen and not p9048_seen and time.time() > deadline - timeout + 10.0:
            log("Toolbox online but TCP 9048 not visible from this host; continuing")
            return True
        if streamer.closed.is_set() and not toolbox_seen:
            log("daemon socket closed before Toolbox online")
            return False
        time.sleep(0.25)
    log("timeout waiting for daemon (toolbox=%s, 9048=%s)" % (toolbox_seen, p9048_seen))
    return toolbox_seen or p9048_seen


def push_hen(ip, daemon_path, util_path, stream_forever=True):
    log("EXPLOIT OK on %s: TCP 9021 open — starting AniketosHEN auto-push" % ip)

    daemon_toolbox = threading.Event()
    daemon = Streamer(ip, daemon_path, "daemon", markers={
        "Toolbox online": daemon_toolbox,
        "welcome to AniketosHEN": daemon_toolbox,
    })
    daemon.start()
    ok = wait_daemon_ready(ip, daemon, daemon_toolbox)
    if not ok:
        log("daemon did not become ready; keeping socket open for logs")
        return False, [daemon], []

    time.sleep(2.0)  # let daemon settle before sending util (direct 9021 path)

    util_started = threading.Event()
    util_attached = threading.Event()
    util = Streamer(ip, util_path, "util", markers={
        "starting AniketosHEN Utilities": util_started,
        "[remote] ShellUI attached": util_attached,
    })
    util.start()
    wait_event(util_attached, 90.0, util, "[remote] ShellUI attached")

    p9021 = port_open(ip, 9021, 1.0)
    p9048 = port_open(ip, 9048, 1.0)
    toolbox_ok = daemon_toolbox.is_set()
    util_ok = util_attached.is_set()
    ok = p9021 and (p9048 or (toolbox_ok and util_ok))
    if ok:
        log("HEN READY on %s — TCP 9021=%s, TCP 9048=%s (daemon Toolbox online=%s, util ShellUI attached=%s)" % (
            ip, "open" if p9021 else "CLOSED", "open" if p9048 else "not visible",
            "yes" if toolbox_ok else "no", "yes" if util_ok else "no"))
        log("check the PS5 Home screen for the ★AniketosHEN stats overlay and Toolbox menu")
    else:
        log("HEN push incomplete on %s — TCP 9021=%s, TCP 9048=%s, Toolbox online=%s, ShellUI attached=%s" % (
            ip, "open" if p9021 else "CLOSED", "open" if p9048 else "not visible",
            "yes" if toolbox_ok else "no", "yes" if util_ok else "no"))
    return ok, [daemon], [util]


def load_bridge(bridge_dir):
    if not bridge_dir:
        return None
    sys.path.insert(0, str(bridge_dir))
    try:
        import ps5_bridge as br  # noqa: E402
        if not hasattr(br, "press"):
            raise RuntimeError("ps5_bridge.press not found")
        return br
    except Exception as exc:
        log("WARNING: could not load controller bridge from %s: %s" % (bridge_dir, exc))
        return None


def bridge_retry(br, reason):
    if br is None:
        log("%s — close User's Guide completely, then reopen it for a fresh WebContent process; watcher continues." % reason)
        return
    log("%s — sending Circle -> Cross via controller bridge for a fresh User's Guide process" % reason)
    time.sleep(1.0)
    try:
        br.press("circle", 100)
        time.sleep(1.0)
        br.press("cross", 100)
    except Exception as exc:
        log("controller bridge press failed: %r" % (exc,))


def check_files(daemon_path, util_path):
    for path, known_name in ((daemon_path, "daemon_1400.elf"), (util_path, "util_1400.elf")):
        if not path.is_file():
            log("ERROR: missing ELF: %s" % path)
            return False
        digest = sha256_file(path)
        expected = KNOWN_SHA256.get(known_name)
        if expected and path.name == known_name and digest != expected:
            log("ERROR: %s sha256 mismatch: got %s expected %s" % (path, digest, expected))
            return False
        log("verified %s (%d bytes, sha256 %s)" % (path.name, path.stat().st_size, digest[:16]))
    return True


def main():
    global LOG_FP
    env_log = os.environ.get("PS5_HOST_LOG", "")
    ap = argparse.ArgumentParser(description="PS5 14.10 auto-HEN watcher + TCP 9021 daemon/util sender")
    ap.add_argument("--host-log", default=env_log or str(ROOT / "host.log"),
                    help="host.py/easy_hen_server.py log path (or PS5_HOST_LOG)")
    ap.add_argument("--ps5", default=os.environ.get("PS5_IP", ""),
                    help="PS5 LAN IP (auto-discovered via TCP 9021 scan if omitted)")
    ap.add_argument("--daemon", default=str(DEFAULT_DAEMON), help="path to daemon_1400.elf")
    ap.add_argument("--util", default=str(DEFAULT_UTIL), help="path to util_1400.elf")
    ap.add_argument("--logs-dir", default=str(DEFAULT_LOGS_DIR))
    ap.add_argument("--bridge-dir", default=os.environ.get("PS5_BRIDGE_DIR", ""),
                    help="optional module dir with ps5_bridge.press(button, duration_ms)")
    ap.add_argument("--no-stream", action="store_true",
                    help="exit after HEN READY instead of streaming logs")
    args = ap.parse_args()

    log_dir = pathlib.Path(args.logs_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / ("auto-hen-%s.log" % stamp)
    LOG_FP = open(log_path, "a", encoding="utf-8")

    log("auto_hen_1410 starting (pid=%d, log=%s)" % (os.getpid(), log_path))
    daemon_path = pathlib.Path(args.daemon)
    util_path = pathlib.Path(args.util)
    if not check_files(daemon_path, util_path):
        return 1

    host_log = pathlib.Path(args.host_log)
    if not host_log.is_file():
        log("WARNING: host log not found yet: %s (will wait)" % host_log)

    bridge = load_bridge(args.bridge_dir)

    # If a previous exploit already left 9021 + 9048 open, nothing left to do.
    if args.ps5 and port_open(args.ps5, 9048, 0.5) and port_open(args.ps5, 9021, 0.5):
        log("HEN already live on %s (9021 + 9048 open); nothing to send" % args.ps5)
        return 0
    startup_ip = find_ps5(args.ps5, wait_s=1.5)
    if startup_ip and port_open(startup_ip, 9021, 0.5):
        if port_open(startup_ip, 9048, 0.5):
            log("HEN already live on %s (9021 + 9048 open)" % startup_ip)
            return 0
        log("found already-open TCP 9021 on %s at startup" % startup_ip)
        ok, streams, _ = push_hen(startup_ip, daemon_path, util_path,
                                  stream_forever=not args.no_stream)
        if not ok:
            log("HEN push did not complete; check logs above")
            if not streamers:
                for s in streams:
                    s.close()
                return 1
        if args.no_stream:
            for s in streams:
                s.close()
            return 0 if ok else 1
        log("streaming daemon/util logs on the persistent TCP 9021 sockets (Ctrl-C to stop)...")
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass
        finally:
            for s in streams:
                s.close()
        return 0

    log("watching %s for 14.10 exploit attempts..." % host_log)
    if bridge is None:
        log("no controller bridge configured: retries after a miss stay manual (close + reopen User's Guide)")

    # Wait for the log file if server is still starting.
    while not host_log.is_file():
        time.sleep(0.5)

    f = open(host_log, "rb")
    f.seek(0, 2)

    attempt = {"pid": None, "tails": None, "tcount": None, "f_ok": None,
               "entry_ok": False, "final_ok": False, "saw_error": False}
    misses = 0
    last_line_at = time.time()
    nudges = 0
    streamers = []

    def handle_attempt_end(pid_text):
        nonlocal misses, attempt, last_line_at, nudges
        log("attempt finished: VERDICT %s (pid=%s f_ok=%s entry_ok=%s final_ok=%s tails=%s)" % (
            pid_text, attempt.get("pid"), attempt.get("f_ok"),
            attempt.get("entry_ok"), attempt.get("final_ok"), attempt.get("tails")))
        ip = find_ps5(args.ps5, wait_s=3.0)
        if ip and port_open(ip, 9021, 0.5):
            if port_open(ip, 9048, 0.5):
                log("exploit success on %s and HEN already running (9021 + 9048 open)" % ip)
                return "already"
            ok, streams, _ = push_hen(ip, daemon_path, util_path,
                                      stream_forever=not args.no_stream)
            streamers.extend(streams)
            return "success" if ok else "push_failed"
        misses += 1
        if attempt.get("f_ok") is None and not attempt.get("entry_ok"):
            reason = "MISS#%d pid=%s (no success markers)" % (misses, pid_text)
        elif attempt.get("f_ok") == 0:
            reason = "MISS#%d pid=%s reclaim miss (ready=0/hit=-1)" % (misses, pid_text)
        else:
            reason = "MISS#%d pid=%s (TCP 9021 did not open)" % (misses, pid_text)
        bridge_retry(bridge, reason)
        attempt = {"pid": None, "tails": None, "tcount": None, "f_ok": None,
                   "entry_ok": False, "final_ok": False, "saw_error": False}
        nudges = 0
        last_line_at = time.time()
        return "miss"

    try:
        while True:
            line = f.readline()
            if line:
                last_line_at = time.time()
                text = line.decode("utf-8", "replace").rstrip("\r\n")
                if "beacon P1410A " in text or "beacon P756A " in text:
                    m = re.search(r"pid=(\d+)", text)
                    attempt = {"pid": m.group(1) if m else "?",
                               "tails": None, "tcount": None, "f_ok": None,
                               "entry_ok": False, "final_ok": False, "saw_error": False}
                    log("attempt started: pid=%s" % attempt["pid"])
                elif "beacon P1410E " in text or "beacon P756E " in text:
                    tails = re.search(r"\|tails=([^|]*)", text)
                    tc = re.search(r"\|tcount=(\d+)", text)
                    attempt["tails"] = tails.group(1) if tails else ""
                    attempt["tcount"] = tc.group(1) if tc else "?"
                    if not attempt["tails"]:
                        log("pid=%s setup: NO tail pages found (tail reclaim will miss; tcount=%s)" % (
                            attempt.get("pid"), attempt["tcount"]))
                elif "beacon P1410F " in text or "beacon P756F " in text:
                    ok = re.search(r"\|ok=(\d+)", text)
                    hit = re.search(r"\|hit=(-?\d+)", text)
                    nc = re.search(r"\|ncand=(\d+)", text)
                    attempt["f_ok"] = int(ok.group(1)) if ok else 0
                    if attempt["f_ok"] == 1:
                        log("pid=%s reclaim HIT: hit=%s ncand=%s" % (
                            attempt.get("pid"), hit.group(1) if hit else "?", nc.group(1) if nc else "?"))
                    else:
                        log("pid=%s reclaim miss: ready=0 hit=%s ncand=%s" % (
                            attempt.get("pid"), hit.group(1) if hit else "?",
                            nc.group(1) if nc else "?"))
                elif "beacon P1410JX " in text and "step=entry" in text:
                    attempt["entry_ok"] = "entryOk=1" in text
                    log("pid=%s elfldr entry: entryOk=%s" % (
                        attempt.get("pid"), "1" if attempt["entry_ok"] else "0"))
                elif "beacon P1410$ " in text or "beacon P756$ " in text:
                    attempt["final_ok"] = ("verifyOk=1" in text and "rootFinal=1" in text)
                    log("pid=%s final: verifyOk=%s rootFinal=%s" % (
                        attempt.get("pid"),
                        "1" if "verifyOk=1" in text else "0",
                        "1" if "rootFinal=1" in text else "0"))
                elif "beacon POC_DONE_ERR" in text:
                    attempt["saw_error"] = True
                    log("pid=%s POC_DONE_ERR: %s" % (attempt.get("pid"), text.split("beacon POC_DONE_ERR", 1)[1].strip()[:120]))
                elif "beacon VERDICT " in text:
                    m = re.search(r"beacon VERDICT (\d+)\s*$", text)
                    if m:
                        result = handle_attempt_end(m.group(1))
                        if result in ("success", "already"):
                            if args.no_stream:
                                for s in streamers:
                                    s.close()
                                return 0
                            if not streamers:
                                return 0
                            log("HEN flow completed; streaming logs (Ctrl-C to stop)...")
                            for s in streamers:
                                s.thread.join()
                            return 0
                        if result == "push_failed":
                            log("HEN push failed; retrying on the next fresh attempt")
                            attempt = {"pid": None, "tails": None, "tcount": None,
                                       "f_ok": None, "entry_ok": False,
                                       "final_ok": False, "saw_error": False}
                            for s in streamers:
                                s.close()
                            streamers.clear()
                            if bridge is not None:
                                bridge_retry(bridge, "retrying after failed HEN push")
                    else:
                        # e.g. VERDICT PACKED_CLEANUP_UNSAFE|... — log but do not treat as success
                        log("non-numeric verdict: %s" % text[:160])
                continue

            # No new log line: if a bridge is armed and an attempt looks stalled,
            # answer the browser's "stop loading?" prompt with No (Left -> Cross).
            if bridge is not None and attempt.get("pid"):
                if time.time() - last_line_at > 6.0 and nudges < 8:
                    log("pid=%s log stalled; bridge: Left -> Cross (No to stop-loading prompt)" % attempt.get("pid"))
                    try:
                        bridge.press("left", 100)
                        time.sleep(0.25)
                        bridge.press("cross", 100)
                    except Exception as exc:
                        log("bridge press failed: %r" % (exc,))
                    nudges += 1
                    last_line_at = time.time()
            time.sleep(0.1)
    except KeyboardInterrupt:
        log("stopping (Ctrl-C)")
    finally:
        for s in streamers:
            s.close()
        try:
            f.close()
        except OSError:
            pass
        with PRINT_LOCK:
            if LOG_FP is not None:
                LOG_FP.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
