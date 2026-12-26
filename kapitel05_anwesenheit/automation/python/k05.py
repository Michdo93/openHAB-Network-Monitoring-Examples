from datetime import datetime

from openhab import Registry, logger, rule
from openhab.triggers import GenericCronTrigger, ItemStateChangeTrigger

KARENZ = 60  # Sekunden, im Alltag eher 600


@rule(name="Anwesenheit aus dem Netzwerk", uid="k05_anwesenheit", runtime_measurement=False,
      triggers=[ItemStateChangeTrigger("K05_Handy_Online", state="ON"),
                GenericCronTrigger("0/15 * * * * ?")])
def anwesenheit(module, input):
    anwesend = Registry.getItem("K05_Anwesend")
    if str(Registry.getItemState("K05_Handy_Online")) == "ON":
        anwesend.postUpdateIfDifferent("ON")
        return
    gesehen = str(Registry.getItemState("K05_Handy_Gesehen"))
    if str(anwesend.getState()) != "ON" or gesehen in ("NULL", "UNDEF"):
        return
    zeitpunkt = datetime.strptime(gesehen[:19] + gesehen[-5:], "%Y-%m-%dT%H:%M:%S%z")
    if (datetime.now().astimezone() - zeitpunkt).total_seconds() > KARENZ:
        logger.info(f"Handy seit mehr als {KARENZ} s weg")
        anwesend.postUpdate("OFF")
