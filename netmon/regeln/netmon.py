# Erzeugt von openhab-netmon - Änderungen in netmon.yaml vornehmen und neu erzeugen.
import time
from datetime import datetime

from openhab import Registry, logger, rule
from openhab.triggers import GenericCronTrigger, GroupStateUpdateTrigger


# Item, Bezeichnung, Items, von denen es abhängt
WATCH = [
    ("NM_router_Online", "Router", []),
    ("NM_router_web_Online", "Router – Weboberfläche", ["NM_router_Online"]),
    ("NM_router_lan_Link", "Router – LAN", ["NM_router_Online"]),
    ("NM_router_wan_Link", "Router – Internet", ["NM_router_Online"]),
    ("NM_nas_Online", "NAS", ["NM_router_Online"]),
    ("NM_nas_smb_Online", "NAS – Dateifreigabe", ["NM_nas_Online", "NM_router_Online"]),
    ("NM_nas_web_Online", "NAS – Weboberfläche", ["NM_nas_Online", "NM_router_Online"]),
    ("NM_drucker_Online", "Drucker", []),
    ("NM_drucker_raw_Online", "Drucker – Druckdienst", ["NM_drucker_Online"]),
    ("NM_server_Online", "Server", ["NM_router_Online"]),
    ("NM_server_ssh_Online", "Server – SSH", ["NM_server_Online", "NM_router_Online"]),
    ("NM_server_mqtt_Online", "Server – MQTT", ["NM_server_Online", "NM_router_Online"]),
    ("NM_server_health_Online", "Server – Health-Check", ["NM_server_Online", "NM_router_Online"]),
    ("NM_kamera_Online", "Kamera", []),
    ("NM_kamera_rtsp_Online", "Kamera – Videostream", ["NM_kamera_Online"]),
]
OFFLINE_AFTER = 45  # Sekunden
since = {}     # nicht erreichbar seit
reported = {}  # gemeldete Ausfälle
last = {}      # letzter Zählerstand


def state(name):
    return str(Registry.getItemState(name))


def report(text):
    logger.info(text)
    Registry.getItem("NM_Message").postUpdate(text)
    Registry.getItem("NM_MessageTime").postUpdate(datetime.now().astimezone())
    # Hier eine Benachrichtigung ergänzen, z. B. per openHAB Cloud:
    # NotificationAction.sendBroadcastNotification(text)


@rule(name="netmon: Ausfälle melden", uid="netmon_ausfaelle", tags=["netmon"],
      runtime_measurement=False,
      triggers=[GenericCronTrigger("0/15 * * * * ?")])
def check_outages(module, input):
    now = time.time()
    for name, label, upstream in WATCH:
        current = state(name)
        if current == "OFF":
            path_up = all(state(up) != "OFF" for up in upstream)
            if not path_up or name not in since:  # Wartezeit läuft nur bei freiem Weg
                since[name] = now
            seconds = now - since[name]
            if path_up and seconds >= OFFLINE_AFTER and name not in reported:
                reported[name] = since[name]
                report(f"{label} ist nicht erreichbar")
        elif current == "ON":
            since.pop(name, None)
            if name in reported:
                minutes = int((now - reported.pop(name)) // 60)
                report(f"{label} ist wieder erreichbar (Ausfall {minutes} min)")
    Registry.getItem("NM_Problems").postUpdateIfDifferent(len(reported))


@rule(name="netmon: Datenrate aus SNMP-Zählern", uid="netmon_datenrate", tags=["netmon"],
      runtime_measurement=False,
      triggers=[GroupStateUpdateTrigger("NM_gCounters")])
def data_rate(module, input):
    event = input["event"]
    try:
        value = int(float(str(event.getItemState())))
    except ValueError:  # NULL oder UNDEF
        return
    name, now = event.getItemName(), time.time()
    old = last.get(name)
    last[name] = (value, now)
    if old is None or value < old[0] or now - old[1] < 1:  # erster Wert oder Neustart
        return
    bits = round((value - old[0]) * 8 / (now - old[1]))
    Registry.getItem(name.replace("Octets", "")).postUpdate(f"{bits} bit/s")
