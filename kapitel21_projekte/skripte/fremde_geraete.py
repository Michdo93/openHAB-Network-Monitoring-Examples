#!/usr/bin/env python3
"""Vergleicht die Nachbartabelle des Kernels mit einer Liste bekannter MAC-Adressen.

Aufruf: fremde_geraete.py bekannte_macs.txt [Schnittstelle]   -> eine Zeile JSON
"""
import json
import re
import subprocess
import sys
from pathlib import Path

MAC = re.compile(r"\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b")

bekannt = set(MAC.findall(Path(sys.argv[1]).read_text(encoding="utf-8").lower()))
befehl = ["ip", "-4", "neigh", "show"] + (["dev", sys.argv[2]] if len(sys.argv) > 2 else [])
tabelle = subprocess.run(befehl, capture_output=True, text=True, check=True).stdout
fremde = {}
for zeile in tabelle.splitlines():
    treffer = MAC.search(zeile)
    if treffer and "FAILED" not in zeile and treffer.group() not in bekannt:
        fremde[treffer.group()] = zeile.split()[0]
print(json.dumps({"unbekannt": [{"mac": m, "ip": ip} for m, ip in sorted(fremde.items())]}))
