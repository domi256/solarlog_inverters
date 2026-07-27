"use strict";

const REFRESH_MS = 5000;
const ENDPOINT = "/api/v1/inverters";

const el = (id) => document.getElementById(id);
const grid = el("grid");
const notice = el("notice");

// Map a Solar-Log operating state to a semantic colour + readable label.
function statusStyle(status) {
  const s = (status || "").toUpperCase();
  if (s === "MPP" || s === "RUNNING" || s === "ON") return { color: "var(--good)", label: status };
  if (s === "OFFLINE" || s === "OFF") return { color: "var(--off)", label: status || "Offline" };
  if (!status) return { color: "var(--off)", label: "No data" };
  return { color: "var(--warn)", label: status };
}

const kW = (watts) => (watts / 1000).toLocaleString("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

function card(inv, maxPower) {
  const status = statusStyle(inv.status);
  const power = inv.power_w ?? 0;
  const share = maxPower > 0 ? Math.max(0, Math.min(100, (power / maxPower) * 100)) : 0;
  const offline = (inv.status || "").toUpperCase() === "OFFLINE";

  const node = document.createElement("article");
  node.className = "card";
  node.dataset.status = offline ? "offline" : "on";

  const head = document.createElement("div");
  head.className = "card__head";

  const idBlock = document.createElement("div");
  const name = document.createElement("div");
  name.className = "card__name";
  name.textContent = inv.name;
  name.title = inv.name;
  const type = document.createElement("div");
  type.className = "card__type";
  type.textContent = inv.type;
  idBlock.append(name, type);

  const badge = document.createElement("span");
  badge.className = "badge";
  badge.style.setProperty("--badge", status.color);
  badge.textContent = status.label;

  head.append(idBlock, badge);

  const figure = document.createElement("div");
  figure.className = "card__figure";
  const value = document.createElement("span");
  value.className = "card__value";
  value.textContent = kW(power);
  value.title = `${power.toLocaleString("en-US")} W`;
  const unit = document.createElement("span");
  unit.className = "card__unit";
  unit.textContent = "kW";
  figure.append(value, unit);

  const bar = document.createElement("div");
  bar.className = "bar";
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", `${Math.round(share)}% of the strongest inverter`);
  const fill = document.createElement("div");
  fill.className = "bar__fill";
  fill.style.width = `${share}%`;
  bar.append(fill);

  node.append(head, figure, bar);
  return node;
}

function render(data) {
  el("host").textContent = data.host;

  const inverters = data.inverters || [];
  const total = data.total_power_w || 0;
  const online = inverters.filter((i) => (i.status || "").toUpperCase() !== "OFFLINE").length;
  const maxPower = inverters.reduce((m, i) => Math.max(m, i.power_w ?? 0), 0);

  el("totalValue").textContent = kW(total);
  el("fleetMeta").textContent = inverters.length
    ? `${inverters.length} inverter${inverters.length === 1 ? "" : "s"} · ${online} online`
    : "No inverters found";

  grid.replaceChildren(...inverters.map((inv) => card(inv, maxPower)));

  if (!inverters.length) {
    showNotice("info", "<strong>No inverters</strong><br>The Solar-Log responded, but no inverters are configured.");
  } else {
    hideNotice();
  }

  setLive("ok", "Live");
  el("updated").textContent = "updated " + new Date().toLocaleTimeString("en-US");
}

function showNotice(kind, html) {
  notice.dataset.kind = kind;
  notice.innerHTML = html;
  notice.hidden = false;
}
function hideNotice() { notice.hidden = true; }

function setLive(state, label) {
  const badge = el("liveBadge");
  badge.dataset.state = state;
  el("liveLabel").textContent = label;
}

async function tick() {
  try {
    const res = await fetch(ENDPOINT, { cache: "no-store" });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${res.status})`);
    }
    render(await res.json());
  } catch (err) {
    setLive("error", "Offline");
    showNotice(
      "error",
      `<strong>Can't reach the Solar-Log</strong><br>${escapeHtml(err.message)}`
    );
  }
}

function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = String(s);
  return d.innerHTML;
}

/* ---- Settings modal (active-hours window) ---- */
const SETTINGS_ENDPOINT = "/api/v1/settings";
const modal = el("settingsModal");
const ahEnabled = el("ahEnabled");
const ahStart = el("ahStart");
const ahEnd = el("ahEnd");
const ahTimes = el("ahTimes");
const modalStatus = el("modalStatus");

function syncTimesVisibility() {
  ahTimes.hidden = !ahEnabled.checked;
}

async function loadSettings() {
  try {
    const res = await fetch(SETTINGS_ENDPOINT, { cache: "no-store" });
    if (!res.ok) return;
    const { active_hours: ah } = await res.json();
    ahEnabled.checked = !!ah.enabled;
    if (ah.start) ahStart.value = ah.start;
    if (ah.end) ahEnd.value = ah.end;
    syncTimesVisibility();
  } catch {
    /* leave defaults */
  }
}

function openModal() {
  modalStatus.hidden = true;
  syncTimesVisibility();
  modal.hidden = false;
}
function closeModal() {
  modal.hidden = true;
}

function setModalStatus(kind, text) {
  modalStatus.dataset.kind = kind;
  modalStatus.textContent = text;
  modalStatus.hidden = false;
}

async function saveSettings() {
  const btn = el("saveSettings");
  btn.disabled = true;
  try {
    const res = await fetch(SETTINGS_ENDPOINT, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        enabled: ahEnabled.checked,
        start: ahStart.value,
        end: ahEnd.value,
      }),
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Save failed (${res.status})`);
    }
    setModalStatus("ok", "Saved.");
    tick(); // reflect the change immediately
    setTimeout(closeModal, 600);
  } catch (err) {
    setModalStatus("error", err.message);
  } finally {
    btn.disabled = false;
  }
}

el("settingsBtn").addEventListener("click", openModal);
el("saveSettings").addEventListener("click", saveSettings);
ahEnabled.addEventListener("change", syncTimesVisibility);
modal.querySelectorAll("[data-close]").forEach((n) => n.addEventListener("click", closeModal));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !modal.hidden) closeModal();
});

loadSettings();
tick();
setInterval(tick, REFRESH_MS);
