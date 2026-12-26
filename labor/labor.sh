#!/usr/bin/env bash
# Virtuelles Labornetz: jedes "Gerät" ist ein Netzwerk-Namespace mit echter IP-Adresse.
#
#   sudo ./labor.sh auf               Netz und Geräte starten
#   sudo ./labor.sh ab                alles wieder entfernen
#   sudo ./labor.sh status            Geräte und Dienste anzeigen
#   sudo ./labor.sh aus nas           Gerät ausschalten
#   sudo ./labor.sh an nas            Gerät einschalten
#   sudo ./labor.sh krank server      /health liefert 503 (gesund: wieder 200)
#   sudo ./labor.sh stoerung kamera 80 20 10   Verzögerung ms, Schwankung ms, Verlust %
set -euo pipefail

ORDNER="$(cd "$(dirname "$0")" && pwd)"
LAUF=/run/netmon-labor
NETZ=192.168.50
BRUECKE=nmlab0

#       Name     Adresse  MAC                 Dienste (dienste.py)
GERAETE="
router   1   02:50:00:00:00:01  http:80
nas      10  02:50:00:00:00:10  tcp:445 http:5000
drucker  20  02:50:00:00:00:20  http:80 tcp:631 tcp:9100
server   30  02:50:00:00:00:30  tcp:22 tcp:1883 http:8080 https:8443
kamera   40  02:50:00:00:00:40  http:80 tcp:554
handy    50  02:50:00:00:00:50  -
pc       60  02:50:00:00:00:60  -
"
SNMP_GERAETE="router nas"

fehler() { echo "Fehler: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || fehler "bitte mit sudo starten"
in_geraet() { local g=$1; shift; ip netns exec "nm-$g" "$@"; }
starte() {   # starte <gerät> <logdatei> <befehl ...>: läuft im Hintergrund weiter
  local g=$1 log=$2; shift 2
  setsid ip netns exec "nm-$g" "$@" >>"$log" 2>&1 </dev/null &
}
zeile() { echo "$GERAETE" | awk -v g="$1" '$1==g'; }
kennt() { [ -n "$(zeile "$1")" ] || fehler "unbekanntes Gerät: $1"; }

dienste_an() {
  local g=$1 dienste
  dienste=$(zeile "$g" | awk '{$1=$2=$3="";print}' | xargs)
  # shellcheck disable=SC2086
  [ "$dienste" = "-" ] || starte "$g" "$LAUF/$g.log" python3 "$ORDNER/dienste.py" \
    --lauf "$LAUF" --name "$g" $dienste
  if [[ " $SNMP_GERAETE " == *" $g "* ]]; then
    starte "$g" /dev/null snmpd -f -Lf "$LAUF/$g-snmpd.log" -C -c "$LAUF/$g-snmpd.conf" \
      -p "$LAUF/$g-snmpd.pid" udp:161
  fi
  if [ "$g" = pc ]; then
    starte pc /dev/null /usr/sbin/sshd -D -f "$LAUF/pc-sshd_config"
  fi
}

dienste_aus() {
  local pid
  for pid in $(ip netns pids "nm-$1" 2>/dev/null); do
    grep -qa labor.sh "/proc/$pid/cmdline" 2>/dev/null || kill "$pid" 2>/dev/null || true
  done
}

vorbereiten() {
  mkdir -p "$LAUF"
  local g
  for g in $SNMP_GERAETE; do
    cat >"$LAUF/$g-snmpd.conf" <<C
rocommunity public $NETZ.0/24
createUser openhab SHA labor-auth-123 AES labor-priv-123
rouser openhab priv
sysName $g
sysLocation Virtuelles Labor
sysContact netmon@example.org
trap2sink $NETZ.2:8162 public
C
  done
  openssl req -x509 -newkey rsa:2048 -nodes -days 20 -subj "/CN=server.labor" \
    -addext "subjectAltName=DNS:server.labor,IP:$NETZ.30" \
    -keyout "$LAUF/tls.key" -out "$LAUF/tls.crt" 2>/dev/null
  # PC: SSH-Zugang, der ausschließlich "herunterfahren" kann
  mkdir -p /run/sshd
  ssh-keygen -q -t ed25519 -N '' -f "$LAUF/pc-host"
  ssh-keygen -q -t ed25519 -N '' -f "$LAUF/openhab-schluessel"
  echo "$NETZ.60 $(cut -d' ' -f1,2 "$LAUF/pc-host.pub")" >"$LAUF/known_hosts"
  echo "restrict,command=\"(sleep 1; $ORDNER/labor.sh aus pc) >/dev/null 2>&1 & echo PC wird heruntergefahren\" $(cat "$LAUF/openhab-schluessel.pub")" \
    >"$LAUF/pc-authorized_keys"
  cat >"$LAUF/pc-sshd_config" <<C
HostKey $LAUF/pc-host
AuthorizedKeysFile $LAUF/pc-authorized_keys
PermitRootLogin forced-commands-only
PasswordAuthentication no
StrictModes no
PidFile none
C
}

auf() {
  ip link show "$BRUECKE" >/dev/null 2>&1 && fehler "Labor läuft schon"
  [ -e "$LAUF" ] && fehler "$LAUF ist noch da, zuerst: labor.sh ab"
  vorbereiten
  ip link add "$BRUECKE" type bridge
  ip addr add "$NETZ.2/24" brd + dev "$BRUECKE"; ip link set "$BRUECKE" up
  local name nr mac dienste
  while read -r name nr mac dienste; do
    [ -n "$name" ] || continue
    ip netns add "nm-$name"
    ip link add "nm-$name" type veth peer name lan0 netns "nm-$name"
    ip link set "nm-$name" master "$BRUECKE" up
    in_geraet "$name" ip link set lan0 address "$mac"
    in_geraet "$name" ip addr add "$NETZ.$nr/24" brd + dev lan0
    in_geraet "$name" ip link set lan0 up; in_geraet "$name" ip link set lo up
    [ "$name" = router ] || in_geraet "$name" ip route add default via "$NETZ.1"
  done <<<"$GERAETE"
  # "Internet" hinter dem Router: Server für den Speedtest
  ip netns add nm-internet
  in_geraet router ip link add wan0 type veth peer name eth0 netns nm-internet
  in_geraet router ip addr add 203.0.113.1/24 dev wan0; in_geraet router ip link set wan0 up
  in_geraet internet ip addr add 203.0.113.10/24 dev eth0
  in_geraet internet ip link set eth0 up; in_geraet internet ip link set lo up
  in_geraet internet ip route add default via 203.0.113.1
  in_geraet router sysctl -qw net.ipv4.ip_forward=1
  ip route add 203.0.113.0/24 via "$NETZ.1"
  starte internet "$LAUF/internet.log" python3 "$ORDNER/dienste.py" --lauf "$LAUF" \
    --name internet speed:80
  while read -r name nr mac dienste; do [ -z "$name" ] || dienste_an "$name"; done <<<"$GERAETE"
  starte pc "$LAUF/pc-wecker.log" python3 "$ORDNER/dienste.py" --lauf "$LAUF" --name pc \
    "wecker:$ORDNER/labor.sh"
  stoerung kamera 40 15 5
  sleep 2; status
}

ab() {
  local ns
  for ns in $(ip netns list 2>/dev/null | awk '/^nm-/{print $1}'); do
    ip netns pids "$ns" 2>/dev/null | xargs -r kill 2>/dev/null || true
    ip netns del "$ns" 2>/dev/null || true
  done
  ip link del "$BRUECKE" 2>/dev/null || true
  rm -rf /run/netmon-labor
  echo "Labor entfernt"
}

aus() {
  kennt "$1"
  dienste_aus "$1"
  if [ "$1" = pc ]; then   # Netzwerkkarte bleibt für Wake-on-LAN wach, antwortet aber nicht
    in_geraet pc sysctl -qw net.ipv4.icmp_echo_ignore_all=1
    in_geraet pc ip link set lan0 arp off
  else
    ip link set "nm-$1" down
  fi
  echo "$1 ist aus"
}

an() {
  kennt "$1"
  if [ "$1" = pc ]; then
    in_geraet pc ip link set lan0 arp on
    in_geraet pc sysctl -qw net.ipv4.icmp_echo_ignore_all=0
  else
    ip link set "nm-$1" up
  fi
  dienste_an "$1"; echo "$1 ist an"
}

stoerung() {   # Gerät verzögert und verliert Ping-Antworten
  local g=$1 pid
  kennt "$g"
  for pid in $(ip netns pids "nm-$g"); do
    grep -qa ping: "/proc/$pid/cmdline" && kill "$pid" || true
  done
  in_geraet "$g" sysctl -qw net.ipv4.icmp_echo_ignore_all=1
  starte "$g" "$LAUF/$g.log" python3 "$ORDNER/dienste.py" --lauf "$LAUF" --name "$g" \
    "ping:$2,$3,$4"
  echo "$g: ${2} ms +/- ${3} ms, ${4} % Verlust"
}

status() {
  local name nr mac dienste z
  while read -r name nr mac dienste; do
    [ -n "$name" ] || continue
    ping -c2 -i0.3 -W1 "$NETZ.$nr" >/dev/null 2>&1 && z=an || z=aus
    printf '%-8s %-15s %-18s %-4s %s\n' "$name" "$NETZ.$nr" "$mac" "$z" "$dienste"
  done <<<"$GERAETE"
}

case "${1:-}" in
  auf|ab|status) "$1" ;;
  an|aus) [ -n "${2:-}" ] || fehler "Gerät fehlt"; "$1" "$2" ;;
  krank)  kennt "${2:-}"; echo krank >"$LAUF/$2.health"; echo "$2: /health liefert 503" ;;
  gesund) kennt "${2:-}"; echo ok >"$LAUF/$2.health"; echo "$2: /health liefert 200" ;;
  stoerung) [ $# -eq 5 ] || fehler "stoerung <gerät> <ms> <schwankung> <verlust %>"
            stoerung "$2" "$3" "$4" "$5" ;;
  *) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
