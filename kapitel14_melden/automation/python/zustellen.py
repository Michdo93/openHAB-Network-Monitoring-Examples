from openhab import rule
from openhab.actions import NotificationAction
from openhab.triggers import ItemStateUpdateTrigger


@rule(triggers=[ItemStateUpdateTrigger("NM_Message")])
def zustellen(module, input):
    NotificationAction.sendBroadcastNotification(str(input["event"].getItemState()))
