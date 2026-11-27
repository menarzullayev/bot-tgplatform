/**
 * Start Template Editor — claudeDesign layout + REST API
 */

const API_BASE = window.location.origin;

function slugFromPath() {
  const parts = window.location.pathname.split("/").filter(Boolean);
  const idx = parts.indexOf("app");
  if (idx >= 0 && parts[idx + 1]) return parts[idx + 1];
  return "platform";
}

const SLUG = slugFromPath();
let token = localStorage.getItem(`tgplatform_jwt_${SLUG}`);
let meta = null;
let lang = "uz";
let viewKey = "customer";
let current = null;

const $ = (id) => document.getElementById(id);

function setStatus(msg, ok = true) {
  const el = $("status");
  el.textContent = msg;
  el.className = "status " + (ok ? "ok" : "err");
}

async function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { ...opts, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

async function ensureAuth() {
  const tg = window.Telegram?.WebApp;
  if (tg) {
    tg.ready();
    tg.expand();
    if (tg.initData) {
      const out = await api(`/auth/webapp/${SLUG}`, {
        method: "POST",
        body: JSON.stringify({ init_data: tg.initData }),
      });
      token = out.access_token;
      localStorage.setItem(`tgplatform_jwt_${SLUG}`, token);
      $("tenant-name").textContent = SLUG;
      return;
    }
  }
  if (!token) {
    const out = await api(`/auth/dev/${SLUG}`, {
      method: "POST",
      body: JSON.stringify({ user_id: 7334856708, role: "owner" }),
    });
    token = out.access_token;
    localStorage.setItem(`tgplatform_jwt_${SLUG}`, token);
  }
  $("tenant-name").textContent = SLUG;
}

function renderLangSwitch() {
  const wrap = $("lang-switch");
  wrap.innerHTML = "";
  (meta?.languages || ["uz", "en", "ru", "tg"]).forEach((code) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "lang-pill" + (code === lang ? " active" : "");
    b.textContent = code;
    b.onclick = () => {
      lang = code;
      renderLangSwitch();
      loadEffective();
    };
    wrap.appendChild(b);
  });
}

function renderViewSelect() {
  const sel = $("view-select");
  sel.innerHTML = "";
  (meta?.views || []).forEach((v) => {
    const o = document.createElement("option");
    o.value = v.key;
    o.textContent = v.label;
    if (v.key === viewKey) o.selected = true;
    sel.appendChild(o);
  });
  sel.onchange = () => {
    viewKey = sel.value;
    loadEffective();
  };
}

function renderIndustrySelect() {
  const sel = $("industry-select");
  sel.innerHTML = "";
  (meta?.industries || []).forEach((ind) => {
    const o = document.createElement("option");
    o.value = ind.code;
    o.textContent = `${ind.icon} ${ind.code}`;
    sel.appendChild(o);
  });
}

function renderPlaceholders(view) {
  const wrap = $("placeholders");
  wrap.innerHTML = "";
  (view?.placeholders || []).forEach((p) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = `{${p}}`;
    chip.onclick = () => {
      const ta = $("html-editor");
      ta.value += `{${p}}`;
      updateLocalPreview();
    };
    wrap.appendChild(chip);
  });
}

function renderButtonsEditor(buttons, catalog) {
  const wrap = $("buttons-editor");
  wrap.innerHTML = "";
  const byId = Object.fromEntries((buttons || []).map((b) => [b.id, b]));
  (catalog || []).forEach((id) => {
    const b = byId[id] || { id, label: id, action: id === "web_app" ? "web_app" : "callback", visible: true };
    const row = document.createElement("div");
    row.className = "button-editor-row";
    row.dataset.id = id;

    const label = document.createElement("input");
    label.type = "text";
    label.value = b.label || id;
    label.dataset.field = "label";

    const style = document.createElement("select");
    style.dataset.field = "style";
    ["", "primary", "success", "danger"].forEach((s) => {
      const o = document.createElement("option");
      o.value = s;
      o.textContent = s || "default";
      if ((b.style || "") === s) o.selected = true;
      style.appendChild(o);
    });

    const vis = document.createElement("input");
    vis.type = "checkbox";
    vis.checked = b.visible !== false;
    vis.title = "Ko'rsatish";

    const idSpan = document.createElement("span");
    idSpan.style.fontSize = "11px";
    idSpan.style.color = "var(--subtle)";
    idSpan.textContent = id;

    row.append(label, style, vis, idSpan);
    wrap.appendChild(row);
  });
}

function collectButtons(catalog) {
  const rows = $("buttons-editor").querySelectorAll(".button-editor-row");
  const out = [];
  rows.forEach((row) => {
    const id = row.dataset.id;
    const label = row.querySelector('[data-field="label"]').value;
    const style = row.querySelector('[data-field="style"]').value || null;
    const visible = row.querySelector('input[type="checkbox"]').checked;
    out.push({
      id,
      label,
      action: id === "web_app" ? "web_app" : "callback",
      callback_data: id === "web_app" ? undefined : id,
      style: style || undefined,
      visible,
    });
  });
  return out;
}

function updateLocalPreview() {
  const html = $("html-editor").value;
  $("preview-html").innerHTML = html.replace(/\{(\w+)\}/g, (_, k) => {
    const samples = { name: "Ali", channels: "3", contacts: "128", pending: "2", done: "2", total: "5" };
    return samples[k] ?? `{${k}}`;
  });
  const pb = $("preview-buttons");
  pb.innerHTML = "";
  $("buttons-editor").querySelectorAll(".button-editor-row").forEach((row) => {
    if (!row.querySelector('input[type="checkbox"]').checked) return;
    const btn = document.createElement("span");
    btn.className = "chip";
    btn.textContent = row.querySelector('[data-field="label"]').value;
    pb.appendChild(btn);
  });
}

async function loadMeta() {
  meta = await api("/start-templates/meta");
  renderLangSwitch();
  renderViewSelect();
  renderIndustrySelect();
}

async function loadEffective() {
  current = await api(`/start-templates/effective?lang=${lang}&view_key=${viewKey}`);
  const viewMeta = meta.views.find((v) => v.key === viewKey);
  renderPlaceholders(viewMeta);
  $("html-editor").value = current.html;
  renderButtonsEditor(current.buttons, viewMeta?.button_catalog);
  $("html-editor").oninput = updateLocalPreview;
  updateLocalPreview();
  setStatus(current.has_override ? "Tenant override faol" : "Platform default", true);
}

async function save() {
  const viewMeta = meta.views.find((v) => v.key === viewKey);
  const body = {
    html: $("html-editor").value,
    buttons: collectButtons(viewMeta?.button_catalog),
    button_layout: current?.button_layout || { order: [], hidden: [] },
  };
  current = await api(`/start-templates/views/${viewKey}?lang=${lang}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
  setStatus("Saqlandi ✓", true);
  updateLocalPreview();
}

async function previewTelegram() {
  const viewMeta = meta.views.find((v) => v.key === viewKey);
  await api("/start-templates/preview", {
    method: "POST",
    body: JSON.stringify({
      lang,
      view_key: viewKey,
      html: $("html-editor").value,
      buttons: collectButtons(viewMeta?.button_catalog),
    }),
  });
  setStatus("Preview Telegram chat'ingizga yuborildi ✓", true);
}

async function applyPreset() {
  const industry = $("industry-select").value;
  current = await api("/start-templates/presets/industry", {
    method: "POST",
    body: JSON.stringify({ industry, lang, view_key: viewKey, business: SLUG }),
  });
  $("html-editor").value = current.html;
  renderButtonsEditor(current.buttons, meta.views.find((v) => v.key === viewKey)?.button_catalog);
  updateLocalPreview();
  setStatus(`Industry preset: ${industry}`, true);
}

async function resetDefault() {
  current = await api(`/start-templates/views/${viewKey}?lang=${lang}`, { method: "DELETE" });
  $("html-editor").value = current.html;
  renderButtonsEditor(current.buttons, meta.views.find((v) => v.key === viewKey)?.button_catalog);
  updateLocalPreview();
  setStatus("Platform default tiklandi", true);
}

async function exportJson() {
  const data = await api("/start-templates/export");
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `start-templates-${SLUG}.json`;
  a.click();
}

async function importJson(file) {
  const text = await file.text();
  const payload = JSON.parse(text);
  await api("/start-templates/import", { method: "POST", body: JSON.stringify(payload) });
  await loadEffective();
  setStatus("Import muvaffaqiyatli", true);
}

function bindUi() {
  $("btn-save").onclick = () => save().catch((e) => setStatus(e.message, false));
  $("btn-preview").onclick = () => previewTelegram().catch((e) => setStatus(e.message, false));
  $("btn-preset").onclick = () => applyPreset().catch((e) => setStatus(e.message, false));
  $("btn-reset").onclick = () => resetDefault().catch((e) => setStatus(e.message, false));
  $("btn-export").onclick = () => exportJson().catch((e) => setStatus(e.message, false));
  $("import-file").onchange = (ev) => {
    const f = ev.target.files?.[0];
    if (f) importJson(f).catch((e) => setStatus(e.message, false));
  };
  $("theme-toggle").onclick = () => {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "dark" ? "" : "dark";
  };
}

(async function main() {
  try {
    bindUi();
    await ensureAuth();
    await loadMeta();
    await loadEffective();
  } catch (e) {
    setStatus("Xato: " + e.message, false);
    console.error(e);
  }
})();
