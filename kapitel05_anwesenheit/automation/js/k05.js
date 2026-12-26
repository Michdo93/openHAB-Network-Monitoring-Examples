const KARENZ = 60; // Sekunden, im Alltag eher 600

rules.JSRule({
  name: 'Anwesenheit aus dem Netzwerk',
  id: 'k05_anwesenheit',
  triggers: [
    triggers.ItemStateChangeTrigger('K05_Handy_Online', undefined, 'ON'),
    triggers.GenericCronTrigger('0/15 * * * * ?')
  ],
  execute: () => {
    const anwesend = items.getItem('K05_Anwesend');
    if (items.getItem('K05_Handy_Online').state === 'ON') {
      if (anwesend.state !== 'ON') anwesend.postUpdate('ON');
      return;
    }
    const gesehen = items.getItem('K05_Handy_Gesehen');
    if (anwesend.state !== 'ON' || gesehen.isUninitialized) return;
    const seit = time.Duration.between(time.toZDT(gesehen), time.toZDT()).seconds();
    if (seit > KARENZ) {
      console.info(`Handy seit mehr als ${KARENZ} s weg`);
      anwesend.postUpdate('OFF');
    }
  }
});
