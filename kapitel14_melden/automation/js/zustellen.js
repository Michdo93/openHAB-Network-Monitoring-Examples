rules.JSRule({
  name: 'Netzwerkmeldung zustellen',
  triggers: [triggers.ItemStateUpdateTrigger('NM_Message')],
  execute: (event) => actions.notificationBuilder(event.receivedState).send()
});
