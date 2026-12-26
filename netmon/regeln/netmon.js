// Erzeugt von openhab-netmon – Änderungen in netmon.yaml vornehmen und neu erzeugen.

// Item, Bezeichnung, Items, von denen es abhängt
const WATCH = [
  ["NM_router_Online", "Router", []],
  ["NM_router_web_Online", "Router – Weboberfläche", ["NM_router_Online"]],
  ["NM_router_lan_Link", "Router – LAN", ["NM_router_Online"]],
  ["NM_router_wan_Link", "Router – Internet", ["NM_router_Online"]],
  ["NM_nas_Online", "NAS", ["NM_router_Online"]],
  ["NM_nas_smb_Online", "NAS – Dateifreigabe", ["NM_nas_Online", "NM_router_Online"]],
  ["NM_nas_web_Online", "NAS – Weboberfläche", ["NM_nas_Online", "NM_router_Online"]],
  ["NM_drucker_Online", "Drucker", []],
  ["NM_drucker_raw_Online", "Drucker – Druckdienst", ["NM_drucker_Online"]],
  ["NM_server_Online", "Server", ["NM_router_Online"]],
  ["NM_server_ssh_Online", "Server – SSH", ["NM_server_Online", "NM_router_Online"]],
  ["NM_server_mqtt_Online", "Server – MQTT", ["NM_server_Online", "NM_router_Online"]],
  ["NM_server_health_Online", "Server – Health-Check", ["NM_server_Online", "NM_router_Online"]],
  ["NM_kamera_Online", "Kamera", []],
  ["NM_kamera_rtsp_Online", "Kamera – Videostream", ["NM_kamera_Online"]]
];
const OFFLINE_AFTER = 45; // Sekunden
const since = new Map(); // nicht erreichbar seit
const reported = new Map(); // gemeldete Ausfälle
const last = new Map(); // letzter Zählerstand

function report (text) {
  console.info(text);
  items.getItem('NM_Message').postUpdate(text);
  items.getItem('NM_MessageTime').postUpdate(time.ZonedDateTime.now());
  // Hier eine Benachrichtigung ergänzen, z. B. per openHAB Cloud:
  // actions.notificationBuilder(text).send();
}

rules.JSRule({
  name: 'netmon: Ausfälle melden',
  id: 'netmon_ausfaelle',
  tags: ['netmon'],
  triggers: [triggers.GenericCronTrigger('0/15 * * * * ?')],
  execute: () => {
    const now = Date.now();
    for (const [name, label, upstream] of WATCH) {
      const state = items.getItem(name).state;
      if (state === 'OFF') {
        const pathUp = upstream.every((up) => items.getItem(up).state !== 'OFF');
        // Solange der Weg zum Gerät gestört ist, läuft die Wartezeit nicht
        if (!pathUp || !since.has(name)) since.set(name, now);
        const seconds = (now - since.get(name)) / 1000;
        if (pathUp && seconds >= OFFLINE_AFTER && !reported.has(name)) {
          reported.set(name, since.get(name));
          report(`${label} ist nicht erreichbar`);
        }
      } else if (state === 'ON') {
        since.delete(name);
        if (reported.has(name)) {
          const minutes = Math.floor((now - reported.get(name)) / 60000);
          reported.delete(name);
          report(`${label} ist wieder erreichbar (Ausfall ${minutes} min)`);
        }
      }
    }
    const problems = items.getItem('NM_Problems');
    if (problems.state !== String(reported.size)) problems.postUpdate(reported.size);
  }
});

rules.JSRule({
  name: 'netmon: Datenrate aus SNMP-Zählern',
  id: 'netmon_datenrate',
  tags: ['netmon'],
  triggers: [triggers.GroupStateUpdateTrigger('NM_gCounters')],
  execute: (event) => {
    const value = Number(event.receivedState ?? event.newState);
    if (Number.isNaN(value)) return;
    const now = Date.now();
    const old = last.get(event.itemName);
    last.set(event.itemName, { value, now });
    if (!old || value < old.value) return; // erster Wert oder Gerät neu gestartet
    const millis = now - old.now;
    if (millis < 1000) return;
    const bits = Math.round((value - old.value) * 8000 / millis);
    items.getItem(event.itemName.replace('Octets', '')).postUpdate(`${bits} bit/s`);
  }
});
