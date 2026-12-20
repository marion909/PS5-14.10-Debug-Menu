#!/usr/bin/env python3
"""Easy PS5 14.00 HEN server.

Serves the existing User's Guide exploit page and automatically sends the
source-rebuilt AniketosHEN bootstrapper to the console as soon as probe757
reports success.  One command, one browser-free copy/paste for testers.

Usage (typical LAN use; ports 443 and 53 need root):
    sudo python3 easy_hen_server.py --ip 192.168.1.50

Remote testers can use a public IP with UDP/53 + TCP/443 forwarded to this
machine.  The console connects back to TCP/9021 on the IP seen by the server;
for testers behind NAT, forward TCP/9021 on their router to the PS5.
"""

import argparse
import functools
import hashlib
import http.server
import os
import re
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import host as base_host  # noqa: E402

DEFAULT_BOOTSTRAPPER = os.path.join(
    ROOT, "artifacts", "aniketoshen-1400", "bootstrapper.elf"
)
LOG_DIR = os.path.join(ROOT, "logs")


def timestamp():
    return datetime.now().strftime("%H:%M:%S")


def say(msg):
    print("[%s] %s" % (timestamp(), msg), flush=True)


def fields(data):
    """Parse probe757's key=value|key=value beacon payload."""
    return dict(re.findall(r"([A-Za-z0-9_]+)=([^|]+)", data))


def port_open(ip, port, timeout=0.5):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


class EasyServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, addr, handler, bootstrapper_path, auto_send=True,
                 verbose=False):
        super().__init__(addr, handler)
        self.auto_send = auto_send
        self.verbose = verbose
        self.bootstrapper_path = bootstrapper_path
        self.bootstrapper = b""
        self.bootstrapper_sha = ""
        if auto_send:
            with open(bootstrapper_path, "rb") as f:
                self.bootstrapper = f.read()
            self.bootstrapper_sha = hashlib.sha256(self.bootstrapper).hexdigest()
        self._lock = threading.Lock()
        self._sending = set()

    def on_beacon(self, tag, data, ip):
        if self.verbose:
            say("beacon %s %s %s" % (ip, tag, data))

        if tag == "P756JX":
            f = fields(data)
            if f.get("step") == "entry":
                ok = f.get("entryOk") == "1"
                say("exploit %s on %s (entryOut=%s)" % (
                    "entry OK" if ok else "entry failed",
                    ip, f.get("out", "?")))
            elif f.get("step") == "unknown" or f.get("err") not in (None, "0"):
                say("beacon P756JX %s %s" % (ip, data[:240]))
        elif tag == "P756$":
            f = fields(data)
            ok = f.get("entryOk") == "1"
            pid = f.get("pid", "?")
            if ok:
                say("EXPLOIT OK on %s (pid=%s) — sending bootstrapper..." % (
                    ip, pid))
                self.start_send(ip)
            else:
                say("exploit missed on %s (pid=%s, hit=%s) — close/reopen "
                    "User's Guide to retry" % (ip, pid, f.get("hit", "?")))
        elif tag == "VERDICT":
            say("verdict %s from %s" % (data, ip))
        elif tag == "POC_DONE":
            say("exploit rounds finished on %s (%s)" % (ip, data))
        elif tag in ("POC_ERR", "POC_PREP_ERR", "POC_FINISH_ERR", "POC_LOAD_RETRY"):
            say("%s %s %s" % (tag, ip, data[:240]))
        elif tag == "LOG" and (data.startswith("[-]") or self.verbose):
            say("console %s %s" % (ip, data[:300]))

    def start_send(self, ip):
        if not self.auto_send:
            say("auto-send disabled; send %s manually to %s:9021" % (
                self.bootstrapper_path, ip))
            return
        with self._lock:
            if ip in self._sending:
                return
            self._sending.add(ip)
        t = threading.Thread(target=self._send_worker, args=(ip,),
                             name="hen-send-" + ip, daemon=True)
        t.start()

    def _send_worker(self, ip):
        os.makedirs(LOG_DIR, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        log_path = os.path.join(LOG_DIR, "easy-%s-%s.log" % (ip, stamp))
        logf = open(log_path, "w", encoding="utf-8")

        def log(msg):
            say(msg)
            logf.write("[%s] %s\n" % (timestamp(), msg))
            logf.flush()

        sock = None
        try:
            log("waiting for TCP 9021 on %s..." % ip)
            deadline = time.time() + 30.0
            last_err = None
            while time.time() < deadline:
                try:
                    sock = socket.create_connection((ip, 9021), timeout=2.0)
                    break
                except OSError as e:
                    last_err = e
                    time.sleep(0.25)
            if sock is None:
                log("FAILED: TCP 9021 did not open on %s (%s)" % (ip, last_err))
                return

            log("sending bootstrapper (%d bytes, sha256 %s) to %s:9021" % (
                len(self.bootstrapper), self.bootstrapper_sha[:16], ip))
            sock.settimeout(90.0)
            t0 = time.time()
            sock.sendall(self.bootstrapper)
            log("sent in %.2f s; reading bootstrapper output..." % (
                time.time() - t0))

            sock.settimeout(1.0)
            saw_done = False
            saw_toolbox = False
            buf = b""
            idle_deadline = time.time() + 240.0
            while time.time() < idle_deadline:
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    continue
                except OSError as e:
                    log("socket read error: %r" % (e,))
                    break
                if not chunk:
                    log("bootstrapper socket closed")
                    break
                buf += chunk
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    if not line:
                        continue
                    log("boot | " + line)
                    if "boot step: done" in line:
                        saw_done = True
                    if "Toolbox online" in line or "welcome to AniketosHEN" in line:
                        saw_toolbox = True
                if saw_done:
                    # One short grace read lets the remaining boot lines arrive.
                    pass
            if buf.strip():
                line = buf.decode("utf-8", "replace").strip()
                log("boot | " + line)
                if "boot step: done" in line:
                    saw_done = True

            open_9048 = port_open(ip, 9048, timeout=1.0)
            if open_9048:
                try:
                    sock.close()
                except OSError:
                    pass
                sock = None
                open_9048 = port_open(ip, 9048, timeout=1.0)
            if saw_done or saw_toolbox or open_9048:
                extra = " (9048 open)" if open_9048 else \
                        " (9048 not visible from server — open on a LAN, or forward it for remote testers)"
                log("HEN READY on %s%s" % (ip, extra))
            else:
                log("bootstrapper finished without 'boot step: done' on %s — "
                    "open User's Guide again to retry" % ip)
            log("log saved to %s" % log_path)
        except Exception as e:
            log("AUTO-SEND ERROR for %s: %r" % (ip, e))
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            logf.close()
            with self._lock:
                self._sending.discard(ip)


class EasyHandler(base_host.RequestHandler):
    def beacon(self):
        tag = self.path[len("/beacon/"):]
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length).decode("utf-8", "replace")
        self.send_response(204)
        self.end_headers()
        self.server.on_beacon(tag, data, self.client_address[0])

    def log_message(self, fmt, *args):
        if self.server.verbose:
            super().log_message(fmt, *args)


def main():
    parser = argparse.ArgumentParser(description="PS5 14.00 easy HEN server")
    parser.add_argument("--port", default=os.environ.get("PS5_HOST_PORT", "443"))
    parser.add_argument("--dns-port", default=os.environ.get("PS5_DNS_PORT", "53"))
    parser.add_argument("--ip", default=os.environ.get("PS5_IP", ""),
                        help="IP the console should use for manuals.playstation.net")
    parser.add_argument("--no-dns", action="store_true",
                        help="serve HTTPS only; configure DNS manually/elsewhere")
    parser.add_argument("--no-autosend", action="store_true",
                        help="do not send bootstrapper over TCP 9021")
    parser.add_argument("--bootstrapper", default=DEFAULT_BOOTSTRAPPER)
    parser.add_argument("--verbose", action="store_true",
                        help="log every beacon and HTTP request")
    args = parser.parse_args()

    try:
        port = int(args.port)
        dns_port = int(args.dns_port)
    except ValueError:
        say("ERROR: invalid --port/--dns-port")
        return 1

    auto_send = not args.no_autosend
    if auto_send and not os.path.isfile(args.bootstrapper):
        say("ERROR: bootstrapper not found: %s" % args.bootstrapper)
        say("Pass --bootstrapper /path/to/bootstrapper.elf")
        return 1

    ip = args.ip or base_host.local_ip()
    if not ip:
        say("ERROR: cannot detect local IP, pass --ip <server-ip>")
        return 1

    if not base_host.ensure_cert():
        say("ERROR: failed to prepare TLS certificate")
        return 1

    dns_process = None
    if not args.no_dns:
        dns_process = base_host.start_dns(ip, dns_port)
        if dns_process is None:
            say("ERROR: DNS failed on port %d (try sudo, or --no-dns)" % dns_port)
            return 1

    os.makedirs(base_host.DUMP_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    handler = functools.partial(EasyHandler, directory=ROOT)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=base_host.CERT)
    try:
        httpd = EasyServer(("0.0.0.0", port), handler, args.bootstrapper,
                           auto_send=auto_send, verbose=args.verbose)
    except OSError as e:
        say("ERROR: cannot bind HTTPS port %d: %s (try sudo)" % (port, e))
        if dns_process is not None:
            dns_process.terminate()
        return 1

    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

    print("")
    print("============================================================")
    print("  PS5 14.00 — EASY HEN SERVER")
    print("============================================================")
    say("HTTPS https://%s:%d/  DNS %s -> %s" % (
        ip, port, "manuals.playstation.net", ip))
    if auto_send:
        say("bootstrapper: %s (%d bytes, sha256 %s)" % (
            args.bootstrapper, len(httpd.bootstrapper),
            httpd.bootstrapper_sha[:16]))
    else:
        say("auto-send: OFF")
    print("")
    print("ON THE PS5 (14.00):")
    print("  1. Settings > Network > Settings > Set Up Internet Connection")
    print("  2. Select your network > Options > Advanced Settings")
    print("  3. DNS Settings: Manual  |  Primary DNS: %s  |  Secondary: blank" % ip)
    print("  4. Save, then open User's Guide from the Guide & Tips card.")
    print("  5. Keep the page open ~20-30 s. HEN should appear on Home.")
    print("     If it misses, close and reopen User's Guide once.")
    print("")
    print("Server log (Ctrl-C to stop):")
    sys.stdout.flush()

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        if dns_process is not None:
            dns_process.terminate()
            try:
                dns_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                dns_process.kill()
            say("DNS stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
