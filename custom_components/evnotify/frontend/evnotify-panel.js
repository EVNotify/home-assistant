/** EVNotify sidebar. Uses HA's existing connection; it never polls the vehicle API. */

const COPY = {
  en: {
    vehicle: "Vehicle",
    menu: "Toggle sidebar",
    configure: "Configure integration",
    loading: "Loading EVNotify…",
    noAccount: "No EVNotify vehicle is available.",
    loadError: "Unable to load vehicle information. Try reopening EVNotify.",
    battery: "Battery",
    sample: "Vehicle sample",
    uploaded: "Server update",
    free: "EVNotify Free",
    legacy: "EVNotify V2 · All telemetry",
    socUpdate: "SOC update",
    extendedUpdate: "Extended data update",
    supportTitle: "Support EVNotify",
    support:
      "Support EVNotify development and help cover growing server costs. Donations are welcome.",
    donate: "Donate with PayPal",
    premium: "Premium active",
    unknown: "Waiting for account status",
    expires: "Active until",
    offline: "Connection unavailable. Showing the last known account status.",
    noReading: "Waiting for vehicle data",
    noValue: "No reading available",
    benefits:
      "EVNotify Premium unlocks more vehicle data and extra app features—and supports ongoing development.",
    activate: "Activate Premium",
    instructionsTitle: "Activate in the EVNotify app",
    instructions:
      "Open the EVNotify app with the same account used here. Go to Settings → Subscription and activate Premium. Home Assistant updates automatically within a minute.",
    locationOff:
      "Location tracking is off. You can enable it in the integration options.",
    locationWaiting: "Waiting for a vehicle location.",
    location: "Location",
    openMap: "Open map",
    batteryGroup: "Battery details",
    chargingGroup: "Charging",
    electricalGroup: "Electrical",
    energyGroup: "Energy",
    drivingGroup: "Driving",
    temperaturesGroup: "Temperatures",
    charging: "Charging",
    notCharging: "Not charging",
    connected: "Connected",
    disconnected: "Disconnected",
    latitude: "Latitude",
    longitude: "Longitude",
    metrics: {
      socDisplay: "Display state of charge",
      socBMS: "BMS state of charge",
      soh: "Battery health",
      batteryCellVoltageMin: "Minimum cell voltage",
      batteryCellVoltageMax: "Maximum cell voltage",
      batteryCellVoltageDelta: "Cell voltage difference",
      batteryFanSpeed: "Battery fan level",
      auxBatteryVoltage: "Auxiliary battery voltage",
      dcBatteryVoltage: "Battery voltage",
      dcBatteryCurrent: "Battery current",
      dcBatteryPower: "Battery power",
      charging: "Charging status",
      slowChargePort: "Slow charge port",
      normalChargePort: "Normal charge port",
      rapidChargePort: "Rapid charge port",
      cec: "Energy charged",
      ced: "Energy discharged",
      speed: "Speed",
      odo: "Odometer",
      batteryMinTemperature: "Minimum battery temperature",
      batteryMaxTemperature: "Maximum battery temperature",
      batteryInletTemperature: "Battery inlet temperature",
      outsideTemperature: "Outside temperature",
      altitude: "Altitude",
      accuracy: "GPS accuracy",
    },
  },
  de: {
    vehicle: "Fahrzeug",
    menu: "Seitenleiste umschalten",
    configure: "Integration konfigurieren",
    loading: "EVNotify wird geladen…",
    noAccount: "Kein EVNotify-Fahrzeug verfügbar.",
    loadError:
      "Die Fahrzeuginformationen konnten nicht geladen werden. Öffne EVNotify erneut.",
    battery: "Akkustand",
    sample: "Fahrzeugmessung",
    uploaded: "Serveraktualisierung",
    free: "EVNotify Free",
    legacy: "EVNotify V2 · Alle Fahrzeugdaten",
    socUpdate: "SOC-Aktualisierung",
    extendedUpdate: "Aktualisierung weiterer Daten",
    supportTitle: "EVNotify unterstützen",
    support:
      "Unterstütze die Weiterentwicklung von EVNotify und hilf, die steigenden Serverkosten zu decken. Spenden sind willkommen.",
    donate: "Mit PayPal spenden",
    premium: "Premium aktiv",
    unknown: "Kontostatus wird geladen",
    expires: "Aktiv bis",
    offline:
      "Verbindung nicht verfügbar. Der zuletzt bekannte Kontostatus wird angezeigt.",
    noReading: "Warten auf Fahrzeugdaten",
    noValue: "Kein Messwert verfügbar",
    benefits:
      "EVNotify Premium schaltet weitere Fahrzeugdaten und zusätzliche App-Funktionen frei – und unterstützt die Weiterentwicklung.",
    activate: "Premium aktivieren",
    instructionsTitle: "In der EVNotify-App aktivieren",
    instructions:
      "Öffne die EVNotify-App mit dem hier verwendeten Konto. Aktiviere Premium unter Einstellungen → Abonnement. Home Assistant aktualisiert den Status innerhalb einer Minute automatisch.",
    locationOff:
      "Die Standortverfolgung ist aus. Du kannst sie in den Optionen der Integration aktivieren.",
    locationWaiting: "Warten auf den Fahrzeugstandort.",
    location: "Standort",
    openMap: "Karte öffnen",
    batteryGroup: "Akkudetails",
    chargingGroup: "Laden",
    electricalGroup: "Elektrische Werte",
    energyGroup: "Energie",
    drivingGroup: "Fahrt",
    temperaturesGroup: "Temperaturen",
    charging: "Lädt",
    notCharging: "Lädt nicht",
    connected: "Verbunden",
    disconnected: "Nicht verbunden",
    latitude: "Breitengrad",
    longitude: "Längengrad",
    metrics: {
      socDisplay: "Angezeigter Akkustand",
      socBMS: "BMS-Akkustand",
      soh: "Akkugesundheit",
      batteryCellVoltageMin: "Minimale Zellspannung",
      batteryCellVoltageMax: "Maximale Zellspannung",
      batteryCellVoltageDelta: "Zellspannungsdifferenz",
      batteryFanSpeed: "Akkulüfterstufe",
      auxBatteryVoltage: "Spannung der Hilfsbatterie",
      dcBatteryVoltage: "Akkuspannung",
      dcBatteryCurrent: "Akkustrom",
      dcBatteryPower: "Akkuleistung",
      charging: "Ladestatus",
      slowChargePort: "Langsamer Ladeanschluss",
      normalChargePort: "Normaler Ladeanschluss",
      rapidChargePort: "Schnellladeanschluss",
      cec: "Geladene Energie",
      ced: "Entladene Energie",
      speed: "Geschwindigkeit",
      odo: "Kilometerstand",
      batteryMinTemperature: "Minimale Akkutemperatur",
      batteryMaxTemperature: "Maximale Akkutemperatur",
      batteryInletTemperature: "Akku-Einlasstemperatur",
      outsideTemperature: "Außentemperatur",
      altitude: "Höhe",
      accuracy: "GPS-Genauigkeit",
    },
  },
};

const GROUPS = [
  [
    "batteryGroup",
    [
      "socDisplay",
      "socBMS",
      "soh",
      "auxBatteryVoltage",
      "batteryCellVoltageMin",
      "batteryCellVoltageMax",
      "batteryCellVoltageDelta",
    ],
  ],
  [
    "chargingGroup",
    ["charging", "slowChargePort", "normalChargePort", "rapidChargePort"],
  ],
  [
    "electricalGroup",
    ["dcBatteryVoltage", "dcBatteryCurrent", "dcBatteryPower"],
  ],
  ["energyGroup", ["cec", "ced"]],
  ["drivingGroup", ["speed", "odo"]],
  [
    "temperaturesGroup",
    [
      "batteryMinTemperature",
      "batteryMaxTemperature",
      "batteryInletTemperature",
      "outsideTemperature",
      "batteryFanSpeed",
    ],
  ],
];

export function languageFor(hass) {
  return String(hass?.locale?.language || hass?.language || "en").startsWith(
    "de",
  )
    ? "de"
    : "en";
}

export function escapeHTML(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (char) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[char],
  );
}

function available(state) {
  return state && !["unknown", "unavailable"].includes(state.state);
}

export function formatValue(state, language, metric = "") {
  const copy = COPY[language];
  if (!available(state)) return "—";
  if (
    ["timestamp", "updatedAt", "lastSocUpdate", "lastExtendedUpdate"].includes(
      metric,
    )
  ) {
    const date = new Date(state.state);
    return Number.isNaN(date.getTime())
      ? "—"
      : new Intl.DateTimeFormat(language, {
          dateStyle: "medium",
          timeStyle: "short",
        }).format(date);
  }
  if (state.state === "on" || state.state === "off") {
    if (metric === "charging")
      return state.state === "on" ? copy.charging : copy.notCharging;
    return state.state === "on" ? copy.connected : copy.disconnected;
  }
  const value = Number(state.state);
  const text = Number.isFinite(value)
    ? new Intl.NumberFormat(language, {
        maximumFractionDigits: [
          "batteryCellVoltageMin",
          "batteryCellVoltageMax",
          "batteryCellVoltageDelta",
        ].includes(metric)
          ? 6
          : 2,
      }).format(value)
    : state.state;
  return `${text}${state.attributes?.unit_of_measurement ? ` ${state.attributes.unit_of_measurement}` : ""}`;
}

export function buildAccounts(registry, devices, states) {
  const entries = registry.filter(
    (entry) => entry.platform === "evnotify" && !entry.disabled_by,
  );
  return entries
    .filter(
      (entry) => entry.unique_id?.endsWith("_soc") && states[entry.entity_id],
    )
    .map((battery) => {
      const device = devices.find(
        (candidate) => candidate.id === battery.device_id,
      );
      const related = entries.filter(
        (entry) => entry.config_entry_id === battery.config_entry_id,
      );
      return {
        id: battery.config_entry_id,
        name: device?.name_by_user || device?.name || "EVNotify",
        battery: battery.entity_id,
        entities: Object.fromEntries(
          related.map((entry) => [
            entry.unique_id.split("_").at(-1),
            entry.entity_id,
          ]),
        ),
      };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
}

export function buildView(hass, registry, devices, selectedId, statuses = []) {
  const language = languageFor(hass);
  const copy = COPY[language];
  const accounts = buildAccounts(registry, devices, hass.states || {});
  const account =
    accounts.find((item) => item.id === selectedId) || accounts[0];
  if (!account)
    return {
      language,
      copy,
      accounts,
      account: null,
      canConfigure: hass.user?.is_admin === true,
    };
  const state = hass.states[account.battery];
  const attrs = state.attributes || {};
  const status = statuses.find((item) => item.entry_id === account.id);
  const apiVersion =
    (status ? status.api_version : attrs.evnotify_api_version) || "v3";
  const premiumValue = status ? status.premium : attrs.evnotify_premium;
  const premium =
    apiVersion === "v2"
      ? null
      : typeof premiumValue === "boolean"
        ? premiumValue
        : null;
  const fullTelemetry = apiVersion === "v2" || premium === true;
  const online =
    (status ? status.api_available : attrs.evnotify_api_available) === true;
  const locationEnabled =
    (status ? status.location_enabled : attrs.evnotify_location_enabled) ===
    true;
  const premiumUntil = status
    ? status.premium_until
    : attrs.evnotify_premium_until;
  const reading = (key) => hass.states[account.entities[key]];
  const groups = GROUPS.map(([title, keys]) => ({
    title: copy[title],
    rows: keys
      .filter((key) => {
        if (apiVersion !== "v2")
          return ![
            "batteryCellVoltageMin",
            "batteryCellVoltageMax",
            "batteryCellVoltageDelta",
            "batteryFanSpeed",
          ].includes(key);
        return key !== "speed" || locationEnabled;
      })
      .map((key) => ({
        key,
        label: copy.metrics[key],
        entity: account.entities[key],
        value: formatValue(reading(key), language, key),
      })),
  }));
  const tracker = reading("latitude");
  const coordinates =
    online &&
    fullTelemetry &&
    locationEnabled &&
    available(tracker) &&
    Number.isFinite(tracker.attributes?.latitude) &&
    Number.isFinite(tracker.attributes?.longitude)
      ? {
          latitude: tracker.attributes.latitude,
          longitude: tracker.attributes.longitude,
        }
      : null;
  return {
    language,
    copy,
    accounts,
    account,
    premium,
    apiVersion,
    fullTelemetry,
    online,
    groups,
    coordinates,
    canConfigure: hass.user?.is_admin === true,
    battery: formatValue(state, language, "soc"),
    timestamps: (apiVersion === "v2"
      ? [
          ["lastSocUpdate", copy.socUpdate],
          ["lastExtendedUpdate", copy.extendedUpdate],
        ]
      : [
          ["timestamp", copy.sample],
          ["updatedAt", copy.uploaded],
        ]
    ).map(([key, label]) => ({
      label,
      value: formatValue(reading(key), language, key),
    })),
    expires: premiumUntil
      ? formatValue({ state: premiumUntil }, language, "timestamp")
      : null,
    locationEnabled,
    locationRows: (apiVersion === "v2"
      ? ["accuracy"]
      : ["altitude", "accuracy"]
    ).map((key) => ({
      key,
      label: copy.metrics[key],
      entity: account.entities[key],
      value: formatValue(reading(key), language, key),
    })),
  };
}

const STYLE = `
  :host{display:block;height:100%;overflow:auto;color:var(--primary-text-color);background:var(--primary-background-color);font-family:var(--paper-font-body1_-_font-family,Roboto,Arial,sans-serif)}
  *{box-sizing:border-box}header{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:12px;min-height:64px;padding:8px 20px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff)}
  h1{font-size:21px;font-weight:500;flex:1;margin:0}h2{font-size:19px;margin:0 0 16px}button,a{font:inherit}button{cursor:pointer}button:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid var(--primary-color);outline-offset:3px}
  .menu{border:0;background:transparent;color:inherit;font-size:24px;padding:8px;border-radius:50%}header a{color:inherit;text-decoration:none;padding:10px;font-size:14px}
  main{max-width:1000px;margin:0 auto;padding:24px;display:grid;gap:20px}.vehicle-select{display:flex;align-items:center;gap:16px}.vehicle-select label{font-weight:500}select{font:inherit;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:8px;padding:10px;max-width:100%}
  .card{background:var(--ha-card-background,var(--card-background-color,#fff));border:var(--ha-card-border-width,1px) solid var(--ha-card-border-color,var(--divider-color,#ddd));border-radius:var(--ha-card-border-radius,12px);padding:24px;box-shadow:var(--ha-card-box-shadow,none)}
  .battery-top{display:flex;justify-content:space-between;align-items:flex-start;gap:16px}.battery-value{font-size:48px;line-height:1.2;font-weight:500;margin:12px 0}.muted{color:var(--secondary-text-color);font-size:14px;line-height:1.5}.badge{display:inline-block;border:1px solid var(--divider-color);border-radius:30px;font-size:13px;font-weight:500;padding:6px 12px;white-space:nowrap}.active{color:var(--success-color,#168240)}
  dl{margin:0}dl div{display:flex;justify-content:space-between;align-items:baseline;gap:20px;padding:9px 0}dt{color:var(--secondary-text-color);line-height:1.5}dd{margin:0;text-align:right;font-weight:500;white-space:nowrap}.timestamps{font-size:14px;border-top:1px solid var(--divider-color);padding-top:10px}.timestamps dd{font-weight:400;white-space:normal}
  .plan{border-top:4px solid var(--primary-color)}.plan p{line-height:1.6;margin:0 0 18px;max-width:720px}.primary{display:inline-block;text-decoration:none;border:0;border-radius:8px;padding:11px 18px;background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:500}.instructions{margin-top:20px;padding-top:18px;border-top:1px solid var(--divider-color)}.instructions h3{margin:0 0 8px;font-size:16px}.instructions p{margin:0}
  .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}.grid .card{min-width:0}.row-button{border:0;padding:0;background:transparent;color:inherit;text-align:right}.row-button:hover{text-decoration:underline}.notice{padding:14px 18px;border-radius:8px;background:var(--ha-card-background,var(--card-background-color));border-left:4px solid var(--warning-color,#e99c00);line-height:1.5}.location a{color:var(--primary-color)}
  @media(max-width:650px){header{padding:8px 12px}main{padding:16px;gap:16px}.grid{grid-template-columns:1fr;gap:16px}.card{padding:18px}.battery-value{font-size:42px}.battery-top{flex-wrap:wrap}header a{font-size:12px}.timestamps div{align-items:flex-start;gap:12px}.timestamps dd{max-width:60%}}
`;

export class EVNotifyPanel extends (globalThis.HTMLElement || class {}) {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._registry = [];
    this._devices = [];
    this._statuses = [];
    this._ready = false;
    this._instructionsOpen = false;
  }

  set hass(value) {
    this._hass = value;
    if (this.isConnected && !this._connection) this._connect();
    this._render();
  }

  connectedCallback() {
    if (this._hass) this._connect();
    this._render();
  }

  disconnectedCallback() {
    this._unsubscribe?.();
    this._statusUnsubscribe?.();
    this._unsubscribe = null;
    this._statusUnsubscribe = null;
    this._connection = null;
  }

  async _connect() {
    if (this._connection) return;
    const connection = this._hass.connection;
    this._connection = connection;
    this._loadRegistry();
    try {
      const unsubscribe = await connection.subscribeMessage(
        (statuses) => {
          this._statuses = statuses;
          this._render();
        },
        { type: "evnotify/subscribe_accounts" },
      );
      if (this.isConnected && this._connection === connection)
        this._statusUnsubscribe = unsubscribe;
      else unsubscribe();
    } catch {
      this._statuses = [];
      this._render();
    }
    try {
      const results = await Promise.allSettled(
        ["entity_registry_updated", "device_registry_updated"].map((type) =>
          connection.subscribeEvents(() => this._loadRegistry(), type),
        ),
      );
      const unsubscribes = results
        .filter((result) => result.status === "fulfilled")
        .map((result) => result.value);
      const unsubscribe = () => unsubscribes.forEach((remove) => remove());
      if (this.isConnected && this._connection === connection)
        this._unsubscribe = unsubscribe;
      else unsubscribe();
    } catch {
      /* State rendering still works if registry events are restricted. */
    }
  }

  async _loadRegistry() {
    if (this._loadingRegistry) {
      this._registryAgain = true;
      return;
    }
    this._loadingRegistry = true;
    try {
      [this._registry, this._devices] = await Promise.all([
        this._hass.callWS({ type: "config/entity_registry/list" }),
        this._hass.callWS({ type: "config/device_registry/list" }),
      ]);
      this._ready = true;
      this._error = false;
    } catch {
      this._error = true;
    } finally {
      this._loadingRegistry = false;
      this._render();
      if (this._registryAgain && this.isConnected) {
        this._registryAgain = false;
        this._loadRegistry();
      }
    }
  }

  _render() {
    if (!this._hass) return;
    const model = buildView(
      this._hass,
      this._registry,
      this._devices,
      this._selectedId,
      this._statuses,
    );
    const signature = JSON.stringify([
      model,
      this._ready,
      this._error,
      this._instructionsOpen,
    ]);
    if (signature === this._signature) return;
    this._signature = signature;
    const {
      copy: t,
      account,
      premium,
      online,
      apiVersion,
      fullTelemetry,
    } = model;
    if (account) this._selectedId = account.id;
    const e = escapeHTML;
    const row = (item) =>
      `<div><dt>${e(item.label)}</dt><dd>${
        item.entity
          ? `<button class="row-button" data-entity="${e(item.entity)}" aria-label="${e(`${item.label}: ${item.value}`)}" title="${e(item.value === "—" ? t.noValue : item.label)}">${e(item.value)}</button>`
          : e(item.value)
      }</dd></div>`;
    let content;
    if (!this._ready || !account) {
      content = `<section class="card" role="status">${e(this._error ? t.loadError : this._ready ? t.noAccount : t.loading)}</section>`;
    } else {
      const plan =
        apiVersion === "v2"
          ? t.legacy
          : premium === true
            ? t.premium
            : premium === false
              ? t.free
              : t.unknown;
      content = `${model.accounts.length > 1 ? `<div class="vehicle-select"><label for="vehicle">${e(t.vehicle)}</label><select id="vehicle">${model.accounts.map((item) => `<option value="${e(item.id)}" ${item.id === account.id ? "selected" : ""}>${e(item.name)}</option>`).join("")}</select></div>` : ""}
        ${!online ? `<div class="notice" role="status">${e(t.offline)}</div>` : ""}
        <section class="card" data-testid="battery-card">
          <div class="battery-top"><h2>${e(account.name)}</h2><span class="badge ${fullTelemetry ? "active" : ""}" data-testid="plan-status">${e(plan)}</span></div>
          <div class="muted">${e(t.battery)}</div><div class="battery-value">${model.battery === "—" ? "—" : e(model.battery)}</div>
          ${model.battery === "—" ? `<p class="muted">${e(t.noReading)}</p>` : ""}
          ${premium && model.expires ? `<p class="muted">${e(t.expires)} ${e(model.expires)}</p>` : ""}
          <dl class="timestamps">${model.timestamps.map((item) => `<div><dt>${e(item.label)}</dt><dd>${e(item.value)}</dd></div>`).join("")}</dl>
        </section>
        ${apiVersion === "v2" ? `<section class="card plan" data-testid="donation-card"><h2>${e(t.supportTitle)}</h2><p>${e(t.support)}</p><a class="primary" href="https://paypal.me/GPlay97" target="_blank" rel="noopener noreferrer">${e(t.donate)}</a></section>` : ""}
        ${apiVersion === "v3" && premium === false ? `<section class="card plan" data-testid="premium-card"><h2>${e(t.free)}</h2><p>${e(t.benefits)}</p><button class="primary" id="activate" aria-expanded="${this._instructionsOpen}" aria-controls="upgrade-instructions">${e(t.activate)}</button>${this._instructionsOpen ? `<div class="instructions" id="upgrade-instructions"><h3>${e(t.instructionsTitle)}</h3><p>${e(t.instructions)}</p></div>` : ""}</section>` : ""}
        ${
          fullTelemetry
            ? `<div class="grid" data-testid="telemetry-grid">${model.groups.map((group) => `<section class="card"><h2>${e(group.title)}</h2><dl>${group.rows.map(row).join("")}</dl></section>`).join("")}</div>
          <section class="card location"><h2>${e(t.location)}</h2>${model.locationEnabled ? `${model.coordinates ? `<dl><div><dt>${e(t.latitude)}</dt><dd>${e(model.coordinates.latitude)}</dd></div><div><dt>${e(t.longitude)}</dt><dd>${e(model.coordinates.longitude)}</dd></div></dl><p><a href="/map">${e(t.openMap)}</a></p>` : `<p class="muted">${e(t.locationWaiting)}</p>`}<dl>${model.locationRows.map(row).join("")}</dl>` : `<p class="muted">${e(t.locationOff)}</p>${model.canConfigure ? `<a href="/config/integrations/integration/evnotify">${e(t.configure)}</a>` : ""}`}</section>`
            : ""
        }`;
    }
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><header><button class="menu" id="menu" aria-label="${e(t.menu)}">☰</button><h1>EVNotify</h1>${model.canConfigure ? `<a href="/config/integrations/integration/evnotify">${e(t.configure)}</a>` : ""}</header><main>${content}</main>`;
    this.shadowRoot.getElementById("menu").onclick = () =>
      this.dispatchEvent(
        new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }),
      );
    const select = this.shadowRoot.getElementById("vehicle");
    if (select)
      select.onchange = () => {
        this._selectedId = select.value;
        this._instructionsOpen = false;
        this._render();
      };
    const activate = this.shadowRoot.getElementById("activate");
    if (activate)
      activate.onclick = () => {
        this._instructionsOpen = !this._instructionsOpen;
        this._render();
        this.shadowRoot.getElementById("activate")?.focus();
      };
    for (const button of this.shadowRoot.querySelectorAll("[data-entity]")) {
      button.onclick = () =>
        this.dispatchEvent(
          new CustomEvent("hass-more-info", {
            detail: { entityId: button.dataset.entity },
            bubbles: true,
            composed: true,
          }),
        );
    }
  }
}

if (globalThis.customElements && !customElements.get("evnotify-panel")) {
  customElements.define("evnotify-panel", EVNotifyPanel);
}
