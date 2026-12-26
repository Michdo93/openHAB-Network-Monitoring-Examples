from java.time import Duration

from openhab import Registry, logger, rule
from openhab.actions import Exec, Things
from openhab.triggers import ItemCommandTrigger, ItemStateChangeTrigger

SSH = ["ssh", "-T", "-i", "/run/netmon-labor/openhab-schluessel",
       "-o", "UserKnownHostsFile=/run/netmon-labor/known_hosts",
       "-o", "BatchMode=yes", "root@192.168.50.60"]


@rule(name="PC wecken oder herunterfahren", uid="k11_power",
      triggers=[ItemCommandTrigger("K11_PC_Power")])
def power(module, input):
    if str(input["event"].getItemCommand()) == "ON":
        pc = Things.getActions("network", "network:pingdevice:k11_pc")
        pc.sendWakeOnLanPacketViaMac()
        logger.info("Magic Packet gesendet")
    else:
        antwort = Exec.executeCommandLine(Duration.ofSeconds(10), *SSH)
        logger.info(f"Antwort: {antwort}")


@rule(name="PC-Schalter folgt der Wirklichkeit", uid="k11_folgen",
      triggers=[ItemStateChangeTrigger("K11_PC_Online")])
def folgen(module, input):
    Registry.getItem("K11_PC_Power").postUpdate(input["event"].getItemState())
