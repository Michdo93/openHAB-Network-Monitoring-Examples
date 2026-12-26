# openHAB Network Monitoring – Beispiele

Begleit-Repository zum Buch **openHAB & Network Monitoring** von Michael Christian Dörflinger.
Es enthält alle Konfigurationen und Regeln aus dem Buch und ein virtuelles Labornetz, in dem
du Geräte ausfallen lassen kannst, ohne ein Kabel zu ziehen.

## Voraussetzungen

- openHAB 5 (getestet mit 5.3.0) auf Linux
- Add-ons: Network, SNMP, Systeminfo, Exec, rrd4j, JSONPath-Transformation, Metrics,
  dazu JavaScript Scripting oder Python Scripting, wenn du die Regeln nicht in Rules DSL nutzt
- Für das Labor: `python3-venv iproute2 iputils-ping iputils-arping snmp snmpd openssh-server openssl nmap`
- Für Kapitel 10 und ab Kapitel 16: [`openhab-netmon`](https://pypi.org/project/openhab-netmon/)
  (Installation in Kapitel 3 und im README des Pakets)

## Schnellstart

```bash
git clone https://github.com/Michdo93/openHAB-Network-Monitoring-Examples.git
cd openHAB-Network-Monitoring-Examples/labor
sudo ./labor.sh auf
sudo ./labor.sh status
```

Danach kopierst du die Dateien eines Kapitels in dein openHAB-Konfigurationsverzeichnis,
zum Beispiel:

```bash
sudo cp ../kapitel04_network/things/*   /etc/openhab/things/
sudo cp ../kapitel04_network/items/*    /etc/openhab/items/
sudo cp ../kapitel04_network/sitemaps/* /etc/openhab/sitemaps/
```

Liegt eine Regel in mehreren Sprachen vor, kopiere **nur eine** Fassung. `exec.whitelist`,
`rrd4j.persist` und Dateien unter `services/` ergänzt du von Hand, falls sie bei dir schon
existieren.

`sudo ./labor.sh ab` entfernt das Labor wieder.

## Inhalt

| Ordner | Kapitel | Inhalt |
|---|---|---|
| `labor/` | 3 | virtuelles Netz `192.168.50.0/24`, Einstellungen des Network-Bindings |
| `kapitel04_network/` | 4 | Ping, TCP-Port und Webadresse prüfen |
| `kapitel05_anwesenheit/` | 5 | Handy erkennen, Karenzzeit (DSL, JavaScript, Python) |
| `kapitel06_speedtest/` | 6 | Internetleitung messen |
| `kapitel07_snmp/` | 7 | Werte und Zähler per SNMP |
| `kapitel08_snmp_raten/` | 8 | Datenrate, SNMPv3, Traps (DSL, JavaScript, Python) |
| `kapitel09_systeminfo/` | 9 | der openHAB-Rechner selbst |
| `kapitel10_exec/` | 10 | Paketverlust, Jitter, Zertifikate |
| `kapitel11_wol/` | 11 | Wake-on-LAN, Herunterfahren per SSH (DSL, JavaScript, Python) |
| `kapitel14_melden/` | 14 | Meldungen zustellen (DSL, JavaScript, Python), Statuslampe |
| `kapitel15_persistence/` | 15 | rrd4j, Regel auf Basis des Verlaufs |
| `kapitel17_metrics/` | 17 | Prometheus-Konfiguration, Auswertung der Metriken |
| `kapitel20_host_power/` | 20 | `hosts.yaml` für openHAB-Host-Power-Scaffolding |
| `kapitel21_projekte/` | 21 | Modem-Neustart, Nachtruhe, fremde Geräte |
| `netmon/` | 12, 13, 19 | `netmon.yaml`, die daraus erzeugten Dateien, Ausfallregeln |

## Zugangsdaten

Die Passwörter in den Beispielen (`labor-auth-123` und ähnliche) gelten nur im virtuellen
Labor. Verwende sie nirgends sonst. Deinen API-Token legst du nach `.env.example` außerhalb
des Repositorys ab.

## Verwandte Projekte

- [openhab-netmon](https://github.com/Michdo93/openhab-netmon) – die Software zum Buch
- [openHAB-Network-Binding-Scaffolding](https://github.com/Michdo93/openHAB-Network-Binding-Scaffolding)
- [openHAB-Host-Power-Scaffolding](https://github.com/Michdo93/openHAB-Host-Power-Scaffolding)

## Unterstützen

Wenn dir das Projekt hilft: [Buy me a coffee](https://buymeacoffee.com/Michdo93)

## Lizenz

MIT, siehe [LICENSE](LICENSE).
