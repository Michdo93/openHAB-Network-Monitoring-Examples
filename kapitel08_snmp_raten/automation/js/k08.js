const letzte = new Map();

rules.JSRule({
  name: 'Datenrate aus Zählern',
  id: 'k08_datenrate',
  triggers: [triggers.GroupStateUpdateTrigger('gK08Zaehler')],
  execute: (event) => {
    const neu = Number(event.receivedState ?? event.newState);
    if (Number.isNaN(neu)) return;
    const jetzt = Date.now();
    const alt = letzte.get(event.itemName);
    letzte.set(event.itemName, { neu, jetzt });
    if (!alt || neu < alt.neu || jetzt - alt.jetzt < 1000) return;
    const bits = Math.round((neu - alt.neu) * 8000 / (jetzt - alt.jetzt));
    items.getItem(event.itemName.replace('Octets', '')).postUpdate(`${bits} bit/s`);
  }
});
