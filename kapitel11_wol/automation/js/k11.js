rules.JSRule({
  name: 'PC wecken oder herunterfahren',
  id: 'k11_power',
  triggers: [triggers.ItemCommandTrigger('K11_PC_Power')],
  execute: (event) => {
    if (event.receivedCommand === 'ON') {
      actions.Things.getActions('network', 'network:pingdevice:k11_pc')
        .sendWakeOnLanPacketViaMac();
      console.info('Magic Packet gesendet');
    } else {
      const antwort = actions.Exec.executeCommandLine(time.Duration.ofSeconds(10), 'ssh', '-T',
        '-i', '/run/netmon-labor/openhab-schluessel',
        '-o', 'UserKnownHostsFile=/run/netmon-labor/known_hosts',
        '-o', 'BatchMode=yes', 'root@192.168.50.60');
      console.info(`Antwort: ${antwort}`);
    }
  }
});

rules.JSRule({
  name: 'PC-Schalter folgt der Wirklichkeit',
  id: 'k11_folgen',
  triggers: [triggers.ItemStateChangeTrigger('K11_PC_Online')],
  execute: (event) => items.getItem('K11_PC_Power').postUpdate(event.newState)
});
