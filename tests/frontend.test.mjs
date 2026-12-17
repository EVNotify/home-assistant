import assert from "node:assert/strict";
import test from "node:test";
import {
  buildAccounts,
  buildView,
  escapeHTML,
  formatValue,
} from "../custom_components/evnotify/frontend/evnotify-panel.js";

const registry = [
  {
    platform: "evnotify",
    unique_id: "hash_123456_soc",
    config_entry_id: "one",
    entity_id: "sensor.renamed_battery",
    device_id: "device1",
  },
  {
    platform: "evnotify",
    unique_id: "hash_123456_dcBatteryPower",
    config_entry_id: "one",
    entity_id: "sensor.power",
    device_id: "device1",
  },
  {
    platform: "evnotify",
    unique_id: "hash_123456_latitude",
    config_entry_id: "one",
    entity_id: "device_tracker.car",
    device_id: "device1",
  },
];
const devices = [
  { id: "device1", name: "EVNotify 123456", name_by_user: "My car" },
];
const state = (value, attributes = {}) => ({ state: value, attributes });
const hass = (attributes = {}, overrides = {}) => ({
  language: "en",
  user: { is_admin: true },
  states: {
    "sensor.renamed_battery": state("0", {
      unit_of_measurement: "%",
      evnotify_premium: false,
      evnotify_api_available: true,
      ...attributes,
    }),
    "sensor.power": state("-7.2", { unit_of_measurement: "kW" }),
    "device_tracker.car": state("not_home", { latitude: 0, longitude: 0 }),
  },
  ...overrides,
});

test("renamed entities and user device names remain grouped by account", () => {
  const accounts = buildAccounts(registry, devices, hass().states);
  assert.equal(accounts[0].name, "My car");
  assert.equal(accounts[0].battery, "sensor.renamed_battery");
  assert.equal(accounts[0].entities.dcBatteryPower, "sensor.power");
  assert.equal(buildView(hass(), registry, devices).battery, "0 %");
});

test("free status and short upgrade copy are explicit", () => {
  const view = buildView(hass(), registry, devices);
  assert.equal(view.premium, false);
  assert.match(view.copy.benefits, /extra app features/);
  assert.match(view.copy.benefits, /supports ongoing development/);
  assert.match(view.copy.instructions, /Settings → Subscription/);
});

test("missing status never becomes a free-account upsell", () => {
  const view = buildView(
    hass({ evnotify_premium: undefined, evnotify_api_available: false }),
    registry,
    devices,
  );
  assert.equal(view.premium, null);
  assert.equal(view.online, false);
});

test("known free account without an uploaded reading still shows its plan", () => {
  const input = hass();
  input.states["sensor.renamed_battery"].state = "unavailable";
  const view = buildView(input, registry, devices);
  assert.equal(view.battery, "—");
  assert.equal(view.premium, false);
  assert.equal(view.online, true);
});

test("German copy and formatting follow the current user's language", () => {
  const view = buildView(
    hass({}, { locale: { language: "de-DE" } }),
    registry,
    devices,
  );
  assert.equal(view.language, "de");
  assert.match(view.copy.instructions, /Einstellungen → Abonnement/);
  assert.equal(
    formatValue(state("-7.2", { unit_of_measurement: "kW" }), "de"),
    "-7,2 kW",
  );
});

test("GPS coordinates require current access, opt-in and a live connection", () => {
  const access = { evnotify_premium: true, evnotify_location_enabled: true };
  assert.deepEqual(buildView(hass(access), registry, devices).coordinates, {
    latitude: 0,
    longitude: 0,
  });
  for (const attrs of [
    { ...access, evnotify_premium: false },
    { ...access, evnotify_location_enabled: false },
    { ...access, evnotify_api_available: false },
  ])
    assert.equal(buildView(hass(attrs), registry, devices).coordinates, null);
});

test("multiple accounts retain selection without mixing telemetry", () => {
  const second = {
    ...registry[0],
    unique_id: "hash_654321_soc",
    config_entry_id: "two",
    entity_id: "sensor.second_battery",
    device_id: "device2",
  };
  const input = hass();
  input.states[second.entity_id] = state("99", {
    unit_of_measurement: "%",
    evnotify_premium: true,
    evnotify_api_available: true,
  });
  const view = buildView(input, [...registry, second], devices, "two");
  assert.equal(view.accounts.length, 2);
  assert.equal(view.account.id, "two");
  assert.equal(view.battery, "99 %");
  assert.equal(view.account.entities.dcBatteryPower, undefined);
});

test("unavailable entities and non-admin users have safe presentation", () => {
  const view = buildView(
    hass({}, { user: { is_admin: false } }),
    registry,
    devices,
  );
  assert.equal(view.canConfigure, false);
  assert.equal(formatValue(state("unavailable"), "en"), "—");
  assert.equal(formatValue(state("off"), "en", "charging"), "Not charging");
  assert.equal(buildAccounts(registry, devices, {}).length, 0);
});

test("user-supplied names and state values cannot inject markup", () => {
  assert.equal(
    escapeHTML('<img src=x onerror="alert(1)">'),
    "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;",
  );
});

test("account subscription supplies plan status when HA hides unavailable attributes", () => {
  const input = hass();
  input.states["sensor.renamed_battery"] = state("unavailable");
  const view = buildView(input, registry, devices, "one", [
    {
      entry_id: "one",
      premium: true,
      premium_until: "2099-01-01T00:00:00Z",
      api_available: false,
      location_enabled: true,
    },
  ]);
  assert.equal(view.premium, true);
  assert.equal(view.online, false);
  assert.equal(view.battery, "—");
  assert.equal(view.coordinates, null);
});
