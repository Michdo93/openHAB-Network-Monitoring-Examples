import json

from openhab import Registry, logger, rule
from openhab.triggers import ItemStateUpdateTrigger

gemeldet = set()


@rule(name="Unbekannte Geräte melden", uid="k21_fremde", runtime_measurement=False,
      triggers=[ItemStateUpdateTrigger("K21_Fremde_JSON")])
def melden(module, input):
    try:
        fremde = json.loads(str(input["event"].getItemState()))["unbekannt"]
    except (ValueError, KeyError):
        return
    Registry.getItem("K21_Fremde").postUpdateIfDifferent(len(fremde))
    for g in fremde:
        if g["mac"] not in gemeldet:
            gemeldet.add(g["mac"])
            text = f"Unbekanntes Gerät {g['mac']} mit Adresse {g['ip']}"
            logger.warn(text)
            Registry.getItem("K21_Eingang").postUpdate(text)
