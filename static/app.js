"use strict";

const $ = (sel) => document.querySelector(sel);
const state = {
  device: "jfet", bias: "self", values: {}, activePreset: "EE02",
  presets: [], devices: {}, biases: {}, pairs: [], result: null,
  seq: 0, timer: null, controller: null,
};

const FIELD_META = {
  vdd: { label: "V<sub>DD</sub>", unit: "V", hint: "Supply เทียบ Ground" },
  vg: { label: "Gate Bias V<sub>G</sub>", unit: "V", hint: "Fixed Bias: V<sub>GS</sub> = V<sub>G</sub>" },
  rd: { label: "R<sub>D</sub>", unit: "kΩ" },
  rs: { label: "R<sub>S</sub>", unit: "kΩ", hint: "Source ลง Ground" },
  rg: { label: "R<sub>G</sub>", unit: "kΩ", hint: "I<sub>G</sub> ≈ 0 → ไม่มีผลต่อ DC" },
  r1: { label: "R<sub>1</sub>", unit: "kΩ", hint: "V<sub>DD</sub> → Gate" },
  r2: { label: "R<sub>2</sub>", unit: "kΩ", hint: "Gate → Ground" },
  idss: { label: "I<sub>DSS</sub>", unit: "mA", hint: "I<sub>D</sub> ที่ V<sub>GS</sub> = 0" },
  vp: { label: "V<sub>P</sub>", unit: "V", hint: "ต้องเป็นค่าลบ (N-channel)" },
  vt: { label: "V<sub>T</sub>", unit: "V", hint: "Threshold > 0" },
  k: { label: "K", unit: "mA/V²", hint: "Conduction parameter" },
};

function fmt(x, d = 3) {
  if (x === null || x === undefined || !Number.isFinite(Number(x))) return "—";
  const n = Number(x);
  const v = Math.abs(n) < 0.5 * Math.pow(10, -d) ? 0 : n;
  return v.toFixed(d);
}
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function init() {
  try {
    const res = await fetch("/api/presets", { cache: "no-store" });
    const meta = await res.json();
    state.presets = meta.presets;
    state.devices = meta.devices;
    state.biases = meta.biases;
    state.pairs = meta.allowed_pairs;
    const start = state.presets.find((p) => p.id === "EE02") || state.presets[0];
    applyPreset(start, false);
    bindStaticEvents();
    await analyze();
  } catch (err) {
    setBanner("invalid", "โหลดแอปไม่สำเร็จ", String(err));
  }
}

function allowedBiases(device) {
  return state.pairs.filter((p) => p.device === device).map((p) => p.bias);
}
function pairInfo(device, bias) {
  return state.pairs.find((p) => p.device === device && p.bias === bias);
}

function bindStaticEvents() {
  $("#device").addEventListener("change", (e) => {
    const device = e.target.value;
    const bias = allowedBiases(device)[0];
    const p = findPreset(device, bias);
    if (p) applyPreset(p);
  });
  $("#bias").addEventListener("change", (e) => {
    const p = findPreset(state.device, e.target.value);
    if (p) applyPreset(p);
  });
  $("#analyzeBtn").addEventListener("click", () => analyze());
}
function findPreset(device, bias) {
  return state.presets.find((p) => p.id && p.id.startsWith("EE") && p.device === device && p.bias === bias);
}

function applyPreset(p, run = true) {
  state.device = p.device;
  state.bias = p.bias;
  state.values = { ...p.values };
  state.activePreset = p.id;
  renderSelects();
  renderPresets();
  renderInputs();
  updateCaseMeta();
  if (run) analyze();
}

function renderPresets() {
  const grid = $("#presetGrid");
  grid.innerHTML = "";
  const main = state.presets.filter((p) => p.id.startsWith("EE"));
  const extra = state.presets.filter((p) => !p.id.startsWith("EE"));
  const makeBtn = (p) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "preset-btn" + (p.id === state.activePreset ? " active" : "") +
      (p.id === "TEST_EE02_LOW_VDD" ? " warn" : "") + (p.id === "TEST_EE07_CUTOFF" ? " cutoff" : "");
    b.dataset.id = p.id;
    const title = p.id.startsWith("EE") ? p.label : p.label;
    b.innerHTML = `<span>${esc(title)}</span>`;
    b.addEventListener("click", () => applyPreset(p));
    return b;
  };
  main.forEach((p) => grid.appendChild(makeBtn(p)));
  extra.forEach((p) => {
    const b = makeBtn(p);
    b.classList.add("extra");
    b.innerHTML = `<span>${esc(p.label)}</span><small>กดเพื่อทดสอบ</small>`;
    grid.appendChild(b);
  });
}

function renderSelects() {
  const devSel = $("#device");
  devSel.innerHTML = state.pairs
    .map((p) => p.device)
    .filter((v, i, a) => a.indexOf(v) === i)
    .map((d) => `<option value="${esc(d)}"${d === state.device ? " selected" : ""}>${esc(state.devices[d])}</option>`)
    .join("");
  const biasSel = $("#bias");
  const allowed = allowedBiases(state.device);
  biasSel.innerHTML = allowed
    .map((b) => `<option value="${esc(b)}"${b === state.bias ? " selected" : ""}>${esc(state.biases[b])}</option>`)
    .join("");
}

function updateCaseMeta() {
  const info = pairInfo(state.device, state.bias);
  const el = $("#caseMeta");
  if (!info) { el.textContent = ""; return; }
  const rgNote = ["fixed", "self", "feedback"].includes(state.bias)
    ? " · R<sub>G</sub> ไม่มีผลต่อ DC (I<sub>G</sub> ≈ 0)" : "";
  el.innerHTML = `<strong>${esc(info.case_id)}</strong> · ${esc(info.title)}<br>โหมด: ${esc(state.devices[state.device])}${rgNote}`;
}

function visibleFields() {
  const f = ["vdd", "rd"];
  if (state.bias === "fixed") f.push("vg");
  if (state.bias === "self" || state.bias === "divider") f.push("rs");
  if (state.bias === "divider") f.push("r1", "r2");
  if (["fixed", "self", "feedback"].includes(state.bias)) f.push("rg");
  if (state.device === "emosfet") f.push("vt", "k");
  else f.push("idss", "vp");
  return f;
}

function renderInputs() {
  const wrap = $("#inputFields");
  const fields = visibleFields();
  let html = "";
  for (const key of fields) {
    const m = FIELD_META[key];
    const val = state.values[key] ?? "";
    const full = ["vg", "vdd"].includes(key) ? " full" : "";
    html += `<div class="input-item${full}">
      <label for="in_${key}"><span>${m.label}</span><span class="unit">${m.unit}</span></label>
      <input id="in_${key}" data-key="${key}" type="number" step="any" inputmode="decimal" value="${esc(val)}" autocomplete="off">
      ${m.hint ? `<span class="hint">${m.hint}</span>` : ""}
    </div>`;
  }
  if (state.bias === "fixed" || state.bias === "feedback") {
    html += `<div class="locked-note">R<sub>S</sub> = 0 kΩ (Source grounded ตาม topology ${state.bias === "feedback" ? "Feedback" : "Fixed Bias"})</div>`;
  }
  if (state.bias === "divider") {
    html += `<div class="locked-note">R<sub>G</sub> ไม่ปรากฏในวงจร Voltage-Divider (ใช้ R<sub>1</sub>, R<sub>2</sub> แทน)</div>`;
  }
  wrap.innerHTML = html;
  wrap.querySelectorAll("input").forEach((inp) => {
    inp.addEventListener("input", () => {
      state.values[inp.dataset.key] = inp.value;
      state.activePreset = null;
      renderPresets();
      scheduleAnalyze();
    });
  });
}

function scheduleAnalyze() {
  clearTimeout(state.timer);
  state.timer = setTimeout(() => analyze(), 140);
}

function setBusy(on) {
  $("#livePill").classList.toggle("busy", on);
}

async function analyze() {
  clearTimeout(state.timer);
  const seq = ++state.seq;
  if (state.controller) state.controller.abort();
  state.controller = new AbortController();
  setBusy(true);
  const payload = { device: state.device, bias: state.bias, ...state.values };
  try {
    const res = await fetch("/api/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload), cache: "no-store", signal: state.controller.signal,
    });
    const data = await res.json();
    if (seq !== state.seq) return; // stale response: never show it
    if (!res.ok) {
      showInputError(data);
      return;
    }
    state.lastResult = data;
    renderResult(data);
  } catch (err) {
    if (err && err.name === "AbortError") return;
    if (seq === state.seq) showInputError({ error: "เชื่อมต่อ Backend ไม่ได้: " + err });
  } finally {
    if (seq === state.seq) setBusy(false);
  }
}

function setBanner(kind, title, sub, icon) {
  const b = $("#statusBanner");
  b.className = "status-banner " + kind;
  b.innerHTML = `<div class="status-icon">${icon ?? (kind === "valid" ? "✓" : kind === "warning" ? "!" : kind === "cutoff" ? "0" : "×")}</div>
    <div><div class="status-title">${esc(title)}</div><div class="status-sub">${sub ?? ""}</div></div>`;
}

function showInputError(data) {
  state.result = null;
  const msg = data.error || "Invalid input";
  const err = $("#inputError");
  err.hidden = false;
  err.textContent = msg;
  setBanner("invalid", "Input Invalid — ไม่คำนวณ Q-Point", "ตรวจแก้ค่า Input แล้วระบบจะคำนวณใหม่จากค่าปัจจุบัน");
  $("#metricGrid").innerHTML = "";
  $("#warningList").innerHTML = "";
  $("#noteList").innerHTML = "";
  $("#regionText").textContent = "—";
  $("#validityText").textContent = "";
  $("#resultTitle").textContent = "";
  $("#equationSteps").innerHTML = "";
  $("#checksBody").innerHTML = "";
  $("#modelBounds").textContent = "";
  $("#schematic").innerHTML = "";
  $("#transferChart").innerHTML = "";
  $("#loadChart").innerHTML = "";
  $("#stamp").textContent = "Input Invalid · " + new Date().toLocaleTimeString("th-TH");
}

function renderResult(data) {
  const err = $("#inputError");
  err.hidden = true;
  err.textContent = "";
  const status = data.status;
  const titleMap = {
    MODEL_VALID: "MODEL_VALID — Saturation Q-Point ใช้ได้",
    WARNING: "WARNING — ผลนี้ไม่ถือเป็น Q-Point ที่ถูกต้อง",
    CUTOFF: "CUTOFF — อุปกรณ์ไม่นำกระแส (I_D = 0 mA)",
  };
  const subMap = {
    MODEL_VALID: `${data.device_label} · ${data.bias_label} · ผ่านเงื่อนไขแบบจำลองและ Saturation`,
    WARNING: (data.warnings || []).map((w) => w.title).join(" · ") || "เงื่อนไขแบบจำลองไม่ผ่าน",
    CUTOFF: `V_GS ≤ ${data.q.threshold_label} = ${fmt(data.q.threshold_v)} V → I_D = 0 mA (ไม่ใช่ Saturation Q-point)`,
  };
  const kind = status === "MODEL_VALID" ? "valid" : status === "WARNING" ? "warning" : "cutoff";
  setBanner(kind, titleMap[status] || status, esc(subMap[status] || ""));

  $("#resultTitle").textContent = data.title;
  $("#schematicTitle").textContent = data.title;
  const warnClass = status === "WARNING" ? " warn" : "";
  const metrics = [
    ["IDQ", data.q.id_ma, "mA", "primary" + warnClass],
    ["VGSQ", data.q.vgs_v, "V", "primary" + warnClass],
    ["VDSQ", data.q.vds_v, "V", "primary" + warnClass],
    ["VG", data.nodes.vg_v, "V", "node"],
    ["VS", data.nodes.vs_v, "V", "node"],
    ["VD", data.nodes.vd_v, "V", "node"],
  ];
  $("#metricGrid").innerHTML = metrics.map(([k, v, u, cls]) =>
    `<div class="metric ${cls}"><div class="k">${k}</div><div class="v">${fmt(v)}<small>${u}</small></div></div>`).join("");

  $("#warningList").innerHTML = (data.warnings || []).map((w) =>
    `<div class="warning-item"><b>${esc(w.title)}</b>${esc(w.message)}</div>`).join("");
  $("#noteList").innerHTML = (data.notes || []).map((n) =>
    `<div class="note-item">${esc(n)}</div>`).join("");
  $("#regionText").textContent = data.region;
  const val = $("#validityText");
  val.textContent = data.operating_point_valid ? "Operating Point Valid" : (status === "CUTOFF" ? "Cutoff state" : "Not a valid Q-point");
  val.className = "validity " + (data.operating_point_valid ? "ok" : "bad");

  renderSchematic(data);
  renderTransferChart(data.transfer_chart || data.transferChart, data);
  renderLoadChart(data.load_chart);
  renderEquations(data);
  $("#stamp").textContent = "คำนวณสด: " + new Date().toLocaleTimeString("th-TH");
}

function renderEquations(data) {
  $("#equationSteps").innerHTML = (data.equations || []).map((s) => `<li>${esc(s)}</li>`).join("");
  $("#checksBody").innerHTML = (data.checks || []).map((c) =>
    `<tr><td>${esc(c.name)}</td><td>${esc(c.expression)}</td><td><span class="${c.pass ? "pass" : "fail"}">${c.pass ? "PASS" : "FAIL"}</span></td></tr>`).join("");
  $("#modelBounds").textContent = "Model bounds: " + data.model_bounds;
}

function shortNum(x) {
  const n = Number(x);
  if (!Number.isFinite(n)) return "—";
  return Number(n.toFixed(3)).toString();
}

function renderSchematic(data) {
  const inp = data.inputs, nodes = data.nodes, dev = data.device, bias = data.bias;
  const wire = [], shapes = [], texts = [];
  const W = (x1, y1, x2, y2, color = "#395f75", width = 2.2) =>
    wire.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}" stroke-linecap="round"/>`);
  const Rv = (x, y, w, h) => shapes.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="#fff" stroke="#395f75" stroke-width="2.2"/>`);
  const Rh = (x, y, w, h) => shapes.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="#fff" stroke="#395f75" stroke-width="2.2"/>`);
  const T = (x, y, s, opts = "") => texts.push(`<text x="${x}" y="${y}" ${opts}>${esc(s)}</text>`);
  const dot = (x, y) => shapes.push(`<circle cx="${x}" cy="${y}" r="3.4" fill="#395f75"/>`);
  const gnd = (x, y) => {
    W(x, y, x + 0, y);
    [ [x - 13, x + 13, y], [x - 8, x + 8, y + 5], [x - 3.5, x + 3.5, y + 10] ].forEach(([a, b, yy]) =>
      wire.push(`<line x1="${a}" y1="${yy}" x2="${b}" y2="${yy}" stroke="#395f75" stroke-width="2.2" stroke-linecap="round"/>`));
  };
  const vLabel = (x, y, name, v, anchor = "start") =>
    T(x, y, `${name} = ${fmt(v, 3)} V`, `class="node-val" text-anchor="${anchor}"`);

  // Top supply rail: +VDD at x=220, y=34
  dot(220, 34);
  T(234, 38, `+VDD = ${fmt(inp.vdd, 2)} V`, 'class="val"');
  // RD between VDD and drain node D (y=118)
  W(220, 34, 220, 48);
  Rv(211, 48, 18, 40);
  W(220, 88, 220, 160);
  dot(220, 118);
  T(239, 62, "R_D", 'class="lab"');
  T(239, 76, `${shortNum(inp.rd)} kΩ`, 'class="val"');
  vLabel(234, 121, "V_D", nodes.vd_v);
  // Gate mesh may connect to the top rail (divider R1)
  if (bias === "divider") W(125, 34, 220, 34);

  // Device symbol, drain top y=160, source bottom y=236, gate y=198
  if (dev === "jfet") {
    W(220, 160, 220, 236, "#2d5d79", 3.8);
    W(160, 198, 216, 198);
    shapes.push(`<polygon points="219,198 204,191 204,205" fill="#395f75"/>`);
    T(238, 151, "JFET N-ch", 'class="dev"');
  } else {
    // MOSFET: isolated gate plate at x=204, channel at x=220
    if (dev === "dmosfet") {
      W(220, 160, 220, 236, "#2d5d79", 4.2);
    } else {
      [[160, 177], [185, 211], [219, 236]].forEach(([a, b]) => W(220, a, 220, b, "#2d5d79", 4.2));
    }
    W(204, 168, 204, 228, "#2d5d79", 2.8);
    W(160, 198, 204, 198);
    // N-channel substrate/source connection with arrow pointing toward channel
    W(220, 198, 248, 198);
    W(248, 198, 248, 236);
    W(220, 236, 248, 236);
    shapes.push(`<polygon points="224,198 237,192 237,204" fill="#395f75"/>`);
    T(238, 150, dev === "dmosfet" ? "d-MOSFET N-ch" : "e-MOSFET N-ch", 'class="dev"');
  }
  dot(160, 198);
  T(150, 193, "G", 'class="lab" text-anchor="end"');

  // Source + RS + ground at x=220
  if (bias === "self" || bias === "divider") {
    W(220, 236, 220, 262);
    dot(220, 252);
    vLabel(234, 256, "V_S", nodes.vs_v);
    Rv(211, 262, 18, 36);
    W(220, 298, 220, 330);
    T(239, 278, "R_S", 'class="lab"');
    T(239, 292, `${shortNum(inp.rs)} kΩ`, 'class="val"');
    gnd(220, 330);
    T(220, 356, "GND", 'class="gnd" text-anchor="middle"');
  } else {
    W(220, 236, 220, 330);
    dot(220, 252);
    vLabel(234, 256, "V_S", nodes.vs_v);
    T(239, 282, "R_S = 0", 'class="lab"');
    T(239, 296, "(source grounded)", 'class="hint"');
    gnd(220, 330);
    T(220, 356, "GND", 'class="gnd" text-anchor="middle"');
  }

  // Gate networks
  if (bias === "fixed") {
    W(160, 198, 138, 198);
    Rh(104, 189, 34, 18);
    W(104, 198, 72, 198);
    shapes.push(`<circle cx="52" cy="198" r="15" fill="#fff" stroke="#395f75" stroke-width="2.2"/>`);
    T(52, 202, "V_G", 'class="lab" text-anchor="middle"');
    T(58, 187, "+", 'class="sign"');
    T(58, 216, "−", 'class="sign"');
    W(72, 198, 67, 198);
    W(52, 213, 52, 300);
    gnd(52, 300);
    T(52, 324, "GND", 'class="gnd" text-anchor="middle"');
    T(121, 181, "R_G", 'class="lab" text-anchor="middle"');
    T(121, 221, `${shortNum(inp.rg)} kΩ`, 'class="val" text-anchor="middle"');
    T(52, 168, `V_G = ${fmt(inp.vg, 3)} V`, 'class="node-val" text-anchor="middle"');
    T(150, 178, `V_G = ${fmt(nodes.vg_v, 3)} V`, 'class="node-val" text-anchor="end"');
    T(150, 168, "I_G ≈ 0", 'class="hint" text-anchor="end"');
  } else if (bias === "self") {
    W(160, 198, 96, 198);
    W(96, 198, 96, 224);
    Rv(87, 224, 18, 36);
    W(96, 260, 96, 300);
    gnd(96, 300);
    T(96, 324, "GND", 'class="gnd" text-anchor="middle"');
    T(114, 238, "R_G", 'class="lab"');
    T(114, 252, `${shortNum(inp.rg)} kΩ`, 'class="val"');
    T(150, 178, `V_G = ${fmt(nodes.vg_v, 3)} V`, 'class="node-val" text-anchor="end"');
    T(150, 168, "I_G ≈ 0", 'class="hint" text-anchor="end"');
  } else if (bias === "divider") {
    W(160, 198, 125, 198);
    dot(125, 198);
    W(125, 34, 125, 78);
    Rv(116, 78, 18, 42);
    W(125, 120, 125, 222);
    Rv(116, 222, 18, 42);
    W(125, 264, 125, 310);
    gnd(125, 310);
    T(125, 334, "GND", 'class="gnd" text-anchor="middle"');
    T(107, 95, "R_1", 'class="lab" text-anchor="end"');
    T(107, 109, `${shortNum(inp.r1)} kΩ`, 'class="val" text-anchor="end"');
    T(107, 239, "R_2", 'class="lab" text-anchor="end"');
    T(107, 253, `${shortNum(inp.r2)} kΩ`, 'class="val" text-anchor="end"');
    vLabel(139, 190, "V_G", nodes.vg_v);
    T(139, 178, "I_G ≈ 0", 'class="hint"');
  } else { // feedback: forward path D -> RG -> G
    W(220, 118, 96, 118);
    W(96, 118, 96, 198);
    W(96, 198, 112, 198);
    Rh(112, 189, 34, 18);
    W(146, 198, 160, 198);
    dot(96, 118);
    T(129, 170, "R_G", 'class="lab" text-anchor="middle"');
    T(129, 221, `${shortNum(inp.rg)} kΩ`, 'class="val" text-anchor="middle"');
    T(156, 148, "D → G feedback", 'class="hint"');
    vLabel(150, 178, "V_G", nodes.vg_v, "end");
    T(150, 168, "I_G ≈ 0", 'class="hint" text-anchor="end"');
  }

  const defs = `<defs><style>
    .lab{font:700 10px "Segoe UI",Tahoma,Arial;fill:#254b64}
    .val{font:600 10px "Segoe UI",Tahoma,Arial;fill:#0b6c66}
    .node-val{font:700 10px "Segoe UI",Tahoma,Arial;fill:#78420e}
    .dev{font:700 10px "Segoe UI",Tahoma,Arial;fill:#34556c}
    .gnd{font:700 9px "Segoe UI",Tahoma,Arial;fill:#637d90}
    .hint{font:400 9px "Segoe UI",Tahoma,Arial;fill:#728a9b}
    .sign{font:700 11px "Segoe UI",Tahoma,Arial;fill:#254b64}
  </style></defs>`;
  $("#schematic").innerHTML =
    `<svg viewBox="0 0 440 368" role="img" aria-label="Schematic ${esc(data.title)}">${defs}${wire.join("")}${shapes.join("")}${texts.join("")}</svg>`;
  $("#schematicNote").innerHTML = (bias === "divider")
    ? "ผังวงจร Voltage-Divider: R<sub>1</sub> จาก V<sub>DD</sub> ไป Gate, R<sub>2</sub> จาก Gate ลง Ground; I<sub>G</sub> ≈ 0 ทำให้ R<sub>1</sub>, R<sub>2</sub> แบ่งแรงดันได้ตรง"
    : (bias === "feedback")
      ? "e-MOSFET Feedback Bias: ประตู Gate เชื่อมกับ Drain ผ่าน R<sub>G</sub>; I<sub>G</sub> ≈ 0 → V<sub>G</sub> = V<sub>D</sub> และ V<sub>GS</sub> = V<sub>DS</sub>"
      : "R<sub>G</sub> ต่ออยู่กับ Gate แต่ I<sub>G</sub> ≈ 0 จึงไม่มีแรงดันตกคร่อม R<sub>G</sub> และ R<sub>G</sub> ไม่เปลี่ยน DC Q-point (สัญลักษณ์อุปกรณ์แยก JFET / d-MOSFET / e-MOSFET ชัดเจน)";
}

let chartUid = 0;

function niceTicks(min, max, target = 5) {
  if (!(max > min)) return [min];
  const raw = (max - min) / target;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const ticks = [];
  const first = Math.ceil((min - 1e-12) / step) * step;
  for (let v = first; v <= max + step * 1e-9; v += step) {
    ticks.push(Math.abs(v) < step * 1e-9 ? 0 : Number(v.toPrecision(12)));
  }
  return ticks;
}
function tickFmt(v, step) {
  const d = Math.max(0, Math.min(4, -Math.floor(Math.log10(step))));
  return Number(v).toFixed(d);
}

function renderXYChart(el, spec, kind) {
  if (!spec) { el.innerHTML = '<div class="muted">ไม่มีข้อมูลกราฟ</div>'; return; }
  const W = 540, H = 340, L = 60, R = 18, T = 24, B = 50;
  const pw = W - L - R, ph = H - T - B;
  const [xmin, xmax] = spec.x_domain;
  const [ymin, ymax] = spec.y_domain;
  const sx = (x) => L + ((x - xmin) / (xmax - xmin)) * pw;
  const sy = (y) => T + ph - ((y - ymin) / (ymax - ymin)) * ph;
  const xt = niceTicks(xmin, xmax);
  const yt = niceTicks(ymin, ymax);
  const xStep = xt.length > 1 ? Math.abs(xt[1] - xt[0]) : (xmax - xmin);
  const yStep = yt.length > 1 ? Math.abs(yt[1] - yt[0]) : (ymax - ymin);
  const id = `clip_${kind}_${++chartUid}`;
  const p = [];
  p.push(`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(kind)} chart">`);
  p.push(`<defs><clipPath id="${id}"><rect x="${L}" y="${T}" width="${pw}" height="${ph}"/></clipPath></defs>`);
  p.push(`<rect x="${L}" y="${T}" width="${pw}" height="${ph}" fill="#fbfdfe" stroke="#dbe7ef"/>`);
  // invalid region shading (JFET VGS > 0)
  if (kind === "transfer" && spec.invalid_region) {
    const a = Math.max(xmin, spec.invalid_region[0]), b = Math.min(xmax, spec.invalid_region[1]);
    if (b > a) {
      const xa = sx(a), xb = sx(b);
      p.push(`<rect x="${xa}" y="${T}" width="${Math.max(0, xb - xa)}" height="${ph}" fill="#fdeceb" opacity=".78"/>`);
      if (xb - xa > 76) {
        p.push(`<text x="${(xa + xb) / 2}" y="${T + 15}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#a53a30">V_GS &gt; 0 · นอกขอบเขต JFET</text>`);
      }
    }
  }
  // grid
  for (const x of xt) {
    const px = sx(x);
    p.push(`<line x1="${px}" y1="${T}" x2="${px}" y2="${T + ph}" stroke="#e4edf3" stroke-width="1"/>`);
    p.push(`<text x="${px}" y="${T + ph + 16}" text-anchor="middle" class="tick-label">${tickFmt(x, xStep)}</text>`);
  }
  for (const y of yt) {
    const py = sy(y);
    p.push(`<line x1="${L}" y1="${py}" x2="${L + pw}" y2="${py}" stroke="#e4edf3" stroke-width="1"/>`);
    p.push(`<text x="${L - 8}" y="${py + 3.5}" text-anchor="end" class="tick-label">${tickFmt(y, yStep)}</text>`);
  }
  // axes
  p.push(`<line x1="${L}" y1="${T}" x2="${L}" y2="${T + ph}" stroke="#8ea5b6" stroke-width="1.5"/>`);
  p.push(`<line x1="${L}" y1="${T + ph}" x2="${L + pw}" y2="${T + ph}" stroke="#8ea5b6" stroke-width="1.5"/>`);
  // labels
  p.push(`<text x="${L + pw / 2}" y="${H - 9}" text-anchor="middle" class="axis-label">${esc(spec.x_label)}</text>`);
  p.push(`<text x="14" y="${T + ph / 2}" text-anchor="middle" class="axis-label" transform="rotate(-90 14 ${T + ph / 2})">${esc(spec.y_label)}</text>`);
  const clipStart = `<g clip-path="url(#${id})">`;
  p.push(clipStart);

  if (kind === "transfer") {
    // threshold marker
    const th = spec.threshold_line;
    if (th && th.value >= xmin && th.value <= xmax) {
      const px = sx(th.value);
      p.push(`<line x1="${px}" y1="${T}" x2="${px}" y2="${T + ph}" stroke="#9aafbe" stroke-width="1.2" stroke-dasharray="3 4"/>`);
      p.push(`<text x="${px + 4}" y="${T + ph - 6}" font-size="9.5" font-weight="700" fill="#688193">${esc(th.label)} = ${fmt(th.value, 2)} V</text>`);
    }
    // transfer curve; JFET invalid positive section drawn dashed red
    const curve = spec.curve || [];
    const valid = [], invalid = [];
    for (const [x, y] of curve) {
      if (spec.invalid_region && x >= 0) invalid.push([x, y]);
      else valid.push([x, y]);
    }
    const pts = (arr) => arr.map(([x, y]) => `${sx(x).toFixed(1)},${sy(y).toFixed(1)}`).join(" ");
    if (valid.length > 1) p.push(`<polyline points="${pts(valid)}" fill="none" stroke="#0b8379" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>`);
    if (invalid.length > 1) p.push(`<polyline points="${pts(invalid)}" fill="none" stroke="#b42318" stroke-width="2.2" stroke-dasharray="5 4" opacity=".8" stroke-linejoin="round"/>`);
    // bias line
    if (spec.bias_line && spec.bias_line.length >= 2) {
      const [a, b] = spec.bias_line;
      p.push(`<line x1="${sx(a[0])}" y1="${sy(a[1])}" x2="${sx(b[0])}" y2="${sy(b[1])}" stroke="#d27a26" stroke-width="2.5" stroke-dasharray="8 4" stroke-linecap="round"/>`);
    }
  } else {
    // load line (never mixed with transfer curve)
    if (spec.load_line && spec.load_line.length >= 2) {
      const [a, b] = spec.load_line;
      p.push(`<line x1="${sx(a[0])}" y1="${sy(a[1])}" x2="${sx(b[0])}" y2="${sy(b[1])}" stroke="#2b6cb0" stroke-width="2.8" stroke-linecap="round"/>`);
    }
  }
  // Q point marker + label
  if (spec.q_point) {
    const [qx, qy] = spec.q_point;
    const px = sx(qx), py = sy(qy);
    if (spec.q_state === "warning") {
      p.push(`<rect x="${px - 5.2}" y="${py - 5.2}" width="10.4" height="10.4" transform="rotate(45 ${px} ${py})" fill="#b42318" stroke="#fff" stroke-width="1.8"/>`);
    } else if (spec.q_state === "cutoff") {
      p.push(`<circle cx="${px}" cy="${py}" r="6.3" fill="#3e6c91" stroke="#fff" stroke-width="2"/>`);
    } else {
      p.push(`<circle cx="${px}" cy="${py}" r="6.3" fill="#b42318" stroke="#fff" stroke-width="2"/>`);
    }
    const qlabel = `Q (${fmt(qx, 2)}, ${fmt(qy, 2)})`;
    const flip = px > L + pw - 126;
    const lx = flip ? px - 10 : px + 10;
    const ly = py < T + 20 ? py + 18 : py - 9;
    p.push(`<text x="${lx}" y="${ly}" text-anchor="${flip ? "end" : "start"}" font-size="10.5" font-weight="800" fill="${spec.q_state === "cutoff" ? "#254d68" : "#8f1d14"}" style="paint-order:stroke;stroke:#fff;stroke-width:3.5px;stroke-linejoin:round">${qlabel}</text>`);
  }
  p.push(`</g></svg>`);
  el.innerHTML = p.join("");
}

function renderTransferChart(spec) {
  renderXYChart($("#transferChart"), spec, "transfer");
}
function renderLoadChart(spec) {
  renderXYChart($("#loadChart"), spec, "load");
}

document.addEventListener("DOMContentLoaded", init);


