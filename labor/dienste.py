#!/usr/bin/env python3
"""Kleine Netzwerkdienste für das virtuelle Labor. Wird von labor.sh gestartet.

  tcp:PORT               nimmt Verbindungen an (Drucker, SMB, MQTT ...)
  http:PORT, https:PORT  Webseite und /health (503 nach "labor.sh krank <name>")
  speed:PORT             Download- und Upload-Ziel für den Speedtest
  ping:MS,JITTER,VERLUST beantwortet Pings verzögert und mit Verlusten
  wecker:SKRIPT          wartet auf Magic Packets und schaltet das Gerät ein
"""
import argparse
import random
import socket
import socketserver
import ssl
import struct
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Tcp(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(2)
        try:
            if self.server.server_address[1] == 22:
                self.request.sendall(b"SSH-2.0-Labor\r\n")
            self.request.recv(64)
        except OSError:
            pass


class Still(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Web(Still):
    name, lauf = "", Path(".")

    def antwort(self, code, text):
        daten = text.encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(daten)))
        self.end_headers()
        self.wfile.write(daten)

    def do_GET(self):
        if self.path == "/health":
            datei = self.lauf / f"{self.name}.health"
            zustand = datei.read_text().strip() if datei.exists() else "ok"
            self.antwort(200 if zustand == "ok" else 503, zustand)
        elif self.path == "/":
            self.antwort(200, f"Hier ist {self.name}")
        else:
            self.antwort(404, "nicht gefunden")

    do_HEAD = do_GET


class Speed(Still):
    """/10M.iso liefert 10 MB mit höchstens 50 Mbit/s; POST nimmt Daten mit 10 Mbit/s an."""
    protocol_version = "HTTP/1.1"
    BLOCK = b"\0" * 65536

    def do_GET(self):
        zahl = "".join(c for c in self.path.rsplit("/", 1)[-1] if c.isdigit()) or "1"
        rest = int(zahl) * 1_000_000
        self.send_response(200)
        self.send_header("Content-Length", str(rest))
        self.end_headers()
        while rest > 0:
            n = min(rest, len(self.BLOCK))
            self.wfile.write(self.BLOCK[:n])
            rest -= n
            time.sleep(n * 8 / 50e6)

    def do_POST(self):
        rest = int(self.headers.get("Content-Length", 0))
        while rest > 0:
            n = len(self.rfile.read(min(rest, 65536)))
            if not n:
                break
            rest -= n
            time.sleep(n * 8 / 10e6)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()


def pruefsumme(daten):
    if len(daten) % 2:
        daten += b"\0"
    s = sum(struct.unpack(f"!{len(daten) // 2}H", daten))
    s = (s >> 16) + (s & 0xFFFF)
    return ~(s + (s >> 16)) & 0xFFFF


def ping(ms, jitter, verlust):
    s = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
    while True:
        paket, absender = s.recvfrom(65535)
        icmp = paket[(paket[0] & 15) * 4:]
        if icmp[0] != 8 or random.uniform(0, 100) < verlust:   # 8 = Echo Request
            continue
        rumpf = icmp[4:]
        antwort = struct.pack("!BBH", 0, 0, pruefsumme(b"\0\0\0\0" + rumpf)) + rumpf
        pause = max(0.0, random.gauss(ms, jitter)) / 1000
        threading.Timer(pause, s.sendto, (antwort, absender)).start()


def wecker(skript):
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
    link = subprocess.run(["ip", "-o", "link", "show", "lan0"],
                          capture_output=True, text=True).stdout
    mac = link.split("link/ether ")[1][:17].replace(":", "")
    muster = b"\xff" * 6 + bytes.fromhex(mac) * 16
    stumm = Path("/proc/sys/net/ipv4/icmp_echo_ignore_all")
    while True:
        if muster in s.recv(2048) and stumm.read_text().strip() == "1":
            print(time.strftime("%H:%M:%S"), "Magic Packet empfangen", flush=True)
            time.sleep(3)   # Zeit zum "Hochfahren"
            subprocess.run([skript, "an", "pc"], start_new_session=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lauf", type=Path, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("dienste", nargs="+")
    a = ap.parse_args()
    Web.name, Web.lauf = a.name, a.lauf
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    for d in a.dienste:
        art, _, wert = d.partition(":")
        if art == "tcp":
            ziel = socketserver.ThreadingTCPServer(("", int(wert)), Tcp).serve_forever
        elif art in ("http", "https"):
            srv = ThreadingHTTPServer(("", int(wert)), Web)
            if art == "https":
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.load_cert_chain(a.lauf / "tls.crt", a.lauf / "tls.key")
                srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
            ziel = srv.serve_forever
        elif art == "speed":
            ziel = ThreadingHTTPServer(("", int(wert)), Speed).serve_forever
        elif art == "ping":
            werte = [float(x) for x in wert.split(",")]
            ziel = lambda w=werte: ping(*w)
        elif art == "wecker":
            ziel = lambda w=wert: wecker(w)
        else:
            raise SystemExit(f"unbekannter Dienst: {d}")
        threading.Thread(target=ziel).start()


if __name__ == "__main__":
    main()
