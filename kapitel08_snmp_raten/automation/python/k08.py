import time

from openhab import Registry, rule
from openhab.triggers import GroupStateUpdateTrigger

letzte = {}


@rule(name="Datenrate aus Zählern", uid="k08_datenrate", runtime_measurement=False,
      triggers=[GroupStateUpdateTrigger("gK08Zaehler")])
def datenrate(module, input):
    event = input["event"]
    try:
        neu = int(float(str(event.getItemState())))
    except ValueError:  # NULL oder UNDEF
        return
    name, jetzt = event.getItemName(), time.time()
    alt = letzte.get(name)
    letzte[name] = (neu, jetzt)
    if alt is None or neu < alt[0] or jetzt - alt[1] < 1:
        return
    bits = round((neu - alt[0]) * 8 / (jetzt - alt[1]))
    Registry.getItem(name.replace("Octets", "")).postUpdate(f"{bits} bit/s")
