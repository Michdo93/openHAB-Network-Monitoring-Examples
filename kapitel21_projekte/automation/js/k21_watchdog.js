// Internet-Wächter: startet das Modem über eine schaltbare Steckdose neu.
const AUSFALL = 60; // Sekunden ohne Internet, im Alltag 300
const PAUSE = 10; // Sekunden stromlos
const SPERRE = 120; // Sekunden bis zum nächsten Versuch, im Alltag 1800
const MAXIMUM = 3; // Neustarts pro Tag
let seit = null;
let gesperrtBis = 0;

rules.JSRule({
  name: 'Internet-Wächter',
  id: 'k21_waechter',
  triggers: [triggers.GenericCronTrigger('0/10 * * * * ?')],
  execute: () => {
    const jetzt = Date.now();
    if (items.getItem('K21_Internet').state !== 'OFF') { seit = null; return; }
    seit = seit ?? jetzt;
    if (items.getItem('K21_Router').state !== 'ON') return; // Fehler liegt im eigenen Netz
    if ((jetzt - seit) / 1000 < AUSFALL || jetzt < gesperrtBis) return;
    const zaehler = items.getItem('K21_Versuche');
    const versuche = zaehler.isUninitialized ? 0 : zaehler.numericState;
    if (versuche >= MAXIMUM) return;
    gesperrtBis = jetzt + SPERRE * 1000;
    zaehler.postUpdate(versuche + 1);
    console.warn(`Internet seit ${Math.round((jetzt - seit) / 1000)} s weg, `
      + `Neustart ${versuche + 1} von ${MAXIMUM}`);
    items.getItem('K21_Steckdose').sendCommand('OFF');
    setTimeout(() => items.getItem('K21_Steckdose').sendCommand('ON'), PAUSE * 1000);
  }
});

rules.JSRule({
  name: 'Internet-Wächter: neuer Tag',
  id: 'k21_neuer_tag',
  triggers: [triggers.GenericCronTrigger('0 0 0 * * ?')],
  execute: () => items.getItem('K21_Versuche').postUpdate(0)
});
