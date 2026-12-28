"use strict";
const GRADES = ["No apparent DR", "Mild", "Moderate", "Severe non-proliferative", "Proliferative"];
const STEPS = { card: "Card", measurements: "Measurements", risk: "Diabetes risk", blood: "Blood test", eyes: "Both eyes", doctor: "Doctor" };
const PLACES = { measurements: "Nurse", blood: "Laboratory", eyes: "Photo room", doctor: "Doctor" };
const ACTIONS = { measurements: "Enter measurements", blood: "Enter blood test", eyes: "Add eye photos", doctor: "Make a decision" };
const EYES = { OD: "Right eye (OD)", OS: "Left eye (OS)" };
const $ = id => document.getElementById(id);
const main = $("main"), sheet = $("sheet");
const percent = p => Math.round(p * 100) + "%";
const day = t => new Date(t).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

// Creates an element. Text is always added as text and never as HTML, so a note cannot run a script.
function h(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && k !== "list") e[k] = v;
    else e.setAttribute(k, v);
  }
  e.append(...children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false));
  return e;
}
async function api(path, method = "GET", body, base = "/api/v1/patients") {
  const form = body instanceof FormData;
  const response = await fetch(base + path, {
    method, body: form || !body ? body : JSON.stringify(body), headers: form || !body ? {} : { "Content-Type": "application/json" } });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) throw new Error(data.error ? data.error.message : "The request failed.");
  return data;
}
const devices = (path, method, body) => api(path, method, body, "/api/v1/devices");
let me = { role: "computer", lan: false };  // which device this is; the server checks it again
const isDoctor = () => ["doctor", "computer"].includes(me.role);
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
const url = code => "/" + encodeURIComponent(code);

/* Side sheet */
function openSheet(title, ...content) {
  sheet.replaceChildren(h("div", { className: "sheet" },
    h("header", {}, h("h2", { id: "sheet-title" }, title), h("button", { onclick: () => sheet.close() }, "Close")), ...content));
  if (!sheet.open) sheet.showModal();
  sheet.scrollTop = 0;
}
sheet.addEventListener("click", e => { if (e.target === sheet) sheet.close(); });
function form(button, fields, send) {
  const error = h("div", { className: "error", role: "alert" }), submit = h("button", { className: "main" }, button);
  return h("form", {
    onsubmit: async e => {
      e.preventDefault();
      error.textContent = "";
      submit.disabled = true;
      try { await send(e.target.elements); } catch (x) { error.textContent = x.message; } finally { submit.disabled = false; }
    }
  }, fields, error, submit);
}
const field = (label, input, hint) => h("label", { className: "field" }, h("span", {}, label), input, hint && h("small", {}, hint));
const number = (name, min, max, value, step = 1) => h("input", { type: "number", name, min, max, step, value: value ?? "", required: true, inputMode: "decimal" });
const check = (name, label, checked = false, disabled = false) =>
  h("label", { className: "check" }, h("input", { type: "checkbox", name, checked, disabled }), label);

/* Queue */
let filter = "all";
async function showList() {
  const { patients } = await api("");
  const place = p => p.route.current || "finished";
  const names = { all: "All", ...PLACES, finished: "Finished" };
  const count = k => k === "all" ? patients.length : patients.filter(p => place(p) === k).length;
  const add = () => h("button", { className: "main", onclick: newPatient }, "New patient");
  const head = h("div", { className: "head" }, h("h1", {}, "Patients"), patients.length > 0 && add());
  if (!patients.length) {
    main.replaceChildren(head, h("div", { className: "empty" }, h("h2", {}, "No patients yet"),
      h("p", {}, "Create a card with a code. Do not use real names."), add()));
    return;
  }
  const rows = patients.filter(p => filter === "all" || place(p) === filter).map(p => h("li", {},
    h("a", { href: "#/patient" + url(p.code) },
      h("span", {}, h("b", {}, p.code), h("small", {}, `${p.age} years, ${p.sex}`)),
      h("span", { className: "dots", "aria-hidden": "true" }, Object.keys(STEPS).map(s => h("i", { className: p.route.steps[s] }))),
      h("span", {}, p.route.current ? "Now: " + PLACES[p.route.current] : "Finished", h("small", {}, p.route.reason)))));
  main.replaceChildren(head,
    h("div", { className: "filters", role: "group", "aria-label": "Show patients by place" }, Object.entries(names).map(([k, n]) =>
      h("button", { "aria-pressed": String(filter === k), onclick: () => { filter = k; showList(); } }, n, h("b", {}, count(k))))),
    rows.length ? h("ul", { className: "list" }, rows) : h("div", { className: "empty" }, "Nobody is waiting here."));
}
function newPatient() {
  const sex = h("select", { name: "sex", required: true }, h("option", { value: "" }, "Choose"), h("option", { value: "female" }, "Female"), h("option", { value: "male" }, "Male"));
  openSheet("New patient", form("Create card", [
    field("Patient code", h("input", { name: "code", required: true, maxLength: 20, pattern: "[A-Za-z0-9\\-]+", autocomplete: "off" }), "Letters, numbers and hyphens, for example P-021. No real names."),
    h("div", { className: "two" }, field("Sex", sex), field("Year of birth", number("year", new Date().getFullYear() - 120, new Date().getFullYear()))),
    check("known", "Diabetes is already diagnosed")
  ], async f => {
    const p = await api("", "POST", { code: f.code.value, sex: f.sex.value, birth_year: +f.year.value, diabetes_known: f.known.checked });
    sheet.close();
    location.hash = "#/patient" + url(p.code);
  }));
}

/* Patient */
let patient = null, wires = null;
async function showPatient(code, visit) {
  patient = await api(url(code) + (visit ? "?visit=" + visit : ""));
  drawPatient();
}
function update(p) { patient = p; drawPatient(); }
function drawPatient() {
  const p = patient, v = p.visit, r = v.route, open = v.is_latest && r.current;
  const labels = { done: "done", now: "now", later: "later", skipped: "not needed" };
  const pick = p.visits.length > 1 && h("select", { "aria-label": "Visit", onchange: e => showPatient(p.code, e.target.value).catch(fail) },
    p.visits.map((x, i) => h("option", { value: x.id, selected: x.id === v.id }, `Visit ${p.visits.length - i}, ${day(x.created_at)}`)));
  main.replaceChildren(...[
    h("a", { className: "back", href: "#/" }, "All patients"),
    h("div", { className: "head" },
      h("div", { style: "display:block" }, h("h1", {}, p.code), h("p", { className: "sub" }, `${p.age} years, ${p.sex}, ${p.diabetes_known ? "diabetes is diagnosed" : "no diagnosed diabetes"}`)),
      h("div", {}, pick, isDoctor() && h("button", { className: "quiet", onclick: removePatient }, "Delete card"))),
    r.current && h("p", { className: "step-now", "aria-hidden": "true" }, `Step ${Object.keys(STEPS).indexOf(r.current) + 1} of 6: ${STEPS[r.current]}`),
    h("ol", { className: "route" }, Object.entries(STEPS).map(([k, n]) =>
      h("li", { className: r.steps[k], ...(r.steps[k] === "now" ? { "aria-current": "step" } : {}) }, h("span", {}, n), h("small", {}, labels[r.steps[k]])))),
    v.pressure_alert && !v.decision && h("p", { className: "warn", role: "alert" }, "Very high blood pressure. Measure it again and tell the doctor now."),
    lowHaemoglobin(v) && h("p", { className: "warn" }, "Haemoglobin is below the range on the sheet, so HbA1c can be wrong. Tell the doctor."),
    h("div", { className: "next" }, h("p", {}, v.decision ? "Decision of the doctor: " + v.decision.next_step : v.is_latest ? r.reason : "This is an old visit. It cannot be changed."),
      h("div", { className: "actions" }, open
        ? [r.current !== "measurements" && h("button", { onclick: addPhoto }, "Add photo"), r.current === "doctor" && !isDoctor() ? h("span", {}, "Waiting for the doctor")
          : h("button", { className: "main", onclick: () => FORMS[r.current]() }, ACTIONS[r.current])]
        : v.is_latest && h("button", { onclick: () => api(url(p.code) + "/visits", "POST").then(update).catch(fail) }, "New visit"))),
    drawMap(p, v), drawLab(v.lab.filter(x => x.name !== "hba1c"))].flat().filter(Boolean));
  requestAnimationFrame(drawWires);
}
const imageUrl = (eye, kind) => `/api/v1/patients${url(patient.code)}/visits/${patient.visit.id}/eyes/${eye}/${kind}?t=${encodeURIComponent(patient.visit.eyes[eye].created_at)}`;
const finalGrade = eye => patient.visit.decision?.["grade_" + eye.toLowerCase()] ?? patient.visit.eyes[eye].grade;
function drawMap(p, v) {
  const m = v.measurements, skipped = s => v.route.steps[s] === "skipped";
  const tile = (key, label, value, note) => h("button", { className: "tile" + (value ? "" : " empty-tile"), "data-key": key, onclick: () => details(key) },
    h("span", {}, label), h("strong", {}, value || (note[0])), value && note[1] && h("span", {}, note[1]));
  const eye = key => {
    const e = v.eyes[key], doctor = !!v.decision;
    const g = e && finalGrade(key);
    return h("button", { className: "tile eye-tile" + (e ? "" : " empty-tile"), "data-key": key, onclick: () => details(key) },
      e ? h("img", { className: "retina", src: imageUrl(key, "image"), alt: "" }) : h("i", { className: "retina none" }),
      h("div", {}, h("span", {}, EYES[key]), h("strong", {}, e ? "Grade " + g : skipped("eyes") ? "Not needed" : "No photo yet"),
        e && h("span", {}, GRADES[g]),
        e && h("div", { className: "scale", "aria-hidden": "true" }, [1, 2, 3, 4].map(i => h("i", { className: i <= g ? "on" : "" }))),
        e && h("span", {}, doctor ? (e.grade === g ? "Doctor confirmed" : "Doctor changed") : "AI result")));
  };
  const extra = v.lab.find(x => x.name === "hba1c"), last = v.blood_tests.at(-1) ?? extra?.value;  // diagnosed diabetes: HbA1c is only shown to the doctor
  const person = h("div", { className: "person" });
  person.innerHTML = PERSON(p.sex === "female");  // constant drawing from this file, no user data
  wires = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  wires.setAttribute("class", "wires");
  wires.setAttribute("aria-hidden", "true");
  return h("section", { className: "map", "aria-label": "Results of the visit" }, wires,
    h("div", { className: "side" }, eye("OD"),
      tile("pressure", "Blood pressure", m && `${m.systolic} / ${m.diastolic}`, ["Not measured", m && (m.bp_medicine ? "Takes medicine" : "No medicine")]),
      tile("blood", "Blood test, HbA1c", last && last.toFixed(1) + "%", [skipped("blood") ? "Not needed" : "No result yet", v.blood_tests.length > 1 ? "Second test" : extra ? day(extra.taken_on) : "First test"])),
    person,
    h("div", { className: "side" }, eye("OS"),
      tile("risk", "Raised blood sugar", v.risk && percent(v.risk.probability), [skipped("risk") ? "Risk is not needed" : "No result yet", v.risk && (v.risk.high ? "Blood test is advised" : "Low risk")]),
      tile("body", "Weight and waist", m && "BMI " + bmi(m).toFixed(1), ["Not measured", m && `Waist ${m.waist_cm} cm`])));
}
const lowHaemoglobin = v => v.blood_tests.length > 0 && v.lab.some(x => x.name === "haemoglobin" && x.low !== null && x.value < x.low);
function drawLab(lab) {
  if (!lab.length) return null;
  return h("section", { className: "lab" }, h("h2", {}, "Other blood results"), h("div", {}, lab.map(x => {
    const { low, high, value } = x, known = low !== null || high !== null, out = (low !== null && value < low) || (high !== null && value > high);
    // The green part is the range from the sheet. The scale is only for the picture.
    const from = low !== null && high !== null ? low - (high - low) : 0, to = low !== null && high !== null ? high + (high - low) : (high ?? low) * 2;
    const at = n => Math.max(2, Math.min(98, (n - from) / (to - from) * 100));
    const a = low === null ? 0 : at(low), b = high === null ? 100 : at(high);
    return h("div", { className: "result" + (out ? " out" : "") }, h("span", {}, x.label), h("strong", {}, `${value} ${x.unit}`),
      known && h("div", { className: "range", "aria-hidden": "true", style: `--a:${a}%;--b:${b - a}%;--v:${at(value)}%` }, h("i"), h("b")),
      h("small", {}, known ? (out ? (high !== null && value > high ? "Above" : "Below") : "In") + " the range " + rangeText(x) : "No range on the sheet", ", " + day(x.taken_on)));
  })));
}
const rangeText = x => x.low !== null && x.high !== null ? `${x.low} to ${x.high}` : x.high !== null ? `up to ${x.high}` : `from ${x.low}`;
const bmi = m => m.weight_kg / (m.height_cm / 100) ** 2;
const PERSON = long => `<svg viewBox="0 0 260 460" width="100%" role="img" aria-label="Diagram of a person">
<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="m"><rect width="260" height="460" fill="url(#fade)"/></mask></defs>
${long ? '<path d="M78 70C72 110 76 142 66 168c20 8 34 4 44-8h40c10 12 24 16 44 8-10-26-6-58-12-98z" fill="#23534e"/>' : ""}<g mask="url(#m)" stroke-linecap="round" stroke-linejoin="round">
<g fill="none" stroke="#8fb5af" stroke-width="35"><path d="M66 200C52 246 48 300 42 392"/><path d="M194 200C208 246 212 300 218 392"/></g>
<g fill="none" stroke="#dcebe8" stroke-width="32"><path d="M66 200C52 246 48 300 42 392"/><path d="M194 200C208 246 212 300 218 392"/></g>
<path d="M110 128v24C106 170 82 172 62 184c-6 20 14 52 18 84 4 30 4 52-2 82-6 32-8 58-8 110h120c0-52-2-78-8-110-6-30-6-52-2-82 4-32 24-64 18-84-20-12-44-14-48-32v-24z" fill="#dcebe8" stroke="#8fb5af" stroke-width="1.5"/>
<path d="M84 186c18 8 32 10 46 10s28-2 46-10" fill="none" stroke="#b5d0cb" stroke-width="1.5"/>
</g>
<g stroke="#8fb5af" stroke-width="1.5"><ellipse cx="82" cy="84" rx="7" ry="13" fill="#dcebe8"/><ellipse cx="178" cy="84" rx="7" ry="13" fill="#dcebe8"/>
<path d="M130 18c32 0 48 24 48 58 0 38-22 66-48 66S82 114 82 76c0-34 16-58 48-58z" fill="#eaf4f2"/></g>
<path d="M82 74c-4-40 18-62 48-62s52 22 48 62c-6-14-12-26-20-32-18 6-42 6-56 0-8 6-14 18-20 32z" fill="#23534e"/>
<g fill="none" stroke="#6d9791" stroke-width="2" stroke-linecap="round"><path d="M100 70q10-6 21-1M139 69q11-5 21 1M130 84v16l-5 4M119 120q11 6 22 0"/></g>
<g data-a="OD"><path d="M99 84q12-12 24 0-12 11-24 0z" fill="#fff" stroke="#23534e" stroke-width="1.5"/><circle cx="111" cy="84" r="5" fill="#d9622b"/></g>
<g data-a="OS"><path d="M137 84q12-12 24 0-12 11-24 0z" fill="#fff" stroke="#23534e" stroke-width="1.5"/><circle cx="149" cy="84" r="5" fill="#d9622b"/></g>
<path data-a="pressure" d="M43 236l33 8-5 34-33-6z" fill="#0e6f64"/>
<path data-a="body" d="M80 326q50 16 100 0" fill="none" stroke="#0e6f64" stroke-width="5" stroke-dasharray="9 4"/>
<path data-a="blood" d="M49 326c7 9 10 13 10 18a10 10 0 0 1-20 0c0-5 3-9 10-18z" fill="#a3271b"/>
<g data-a="risk"><circle cx="142" cy="276" r="13" fill="#fff" stroke="#0e6f64" stroke-width="1.5"/><path d="M142 269v8M142 281v1" stroke="#0e6f64" stroke-width="3" stroke-linecap="round"/></g>
</svg>`;
function drawWires() {
  if (!wires?.isConnected) return;
  const base = wires.getBoundingClientRect();
  wires.replaceChildren(...["OD", "OS", "pressure", "body", "blood", "risk"].map(k => {
    const a = main.querySelector(`[data-a="${k}"]`).getBoundingClientRect(), tile = main.querySelector(`[data-key="${k}"]`), b = tile.getBoundingClientRect();
    const left = b.left < a.left, x1 = (left ? b.right : b.left) - base.left, y1 = b.top + b.height / 2 - base.top;
    const x2 = (k === "body" ? a.right : k === "pressure" || k === "blood" ? a.left : a.left + a.width / 2) - base.left, y2 = a.top + a.height / 2 - base.top, mid = (x1 + x2) / 2;
    const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
    line.setAttribute("d", `M${x1} ${y1}C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}`);
    line.setAttribute("class", (k.length === 2 ? "eye " : "") + (tile.classList.contains("empty-tile") ? "off" : ""));
    return line;
  }));
}
new ResizeObserver(drawWires).observe(main);

/* Details by click */
function details(key) {
  const v = patient.visit, m = v.measurements, r = v.route;
  if (key === "OD" || key === "OS") return eyeDetails(key);
  const canChange = v.is_latest && m && !v.blood_tests.length && !Object.keys(v.eyes).length && !v.decision;
  const change = canChange && h("button", { onclick: () => FORMS.measurements() }, "Correct the measurements");
  const nothing = step => [h("p", {}, r.steps[step] === "skipped" ? "This step is not needed at this visit." : "There is no result yet."),
    v.is_latest && r.current === step && h("button", { className: "main", onclick: () => FORMS[step]() }, ACTIONS[step])];
  const table = rows => h("dl", {}, rows.map(([a, b]) => [h("dt", {}, a), h("dd", {}, b)]));
  if (key === "pressure") return openSheet("Blood pressure", ...(m ? [table([["Upper", m.systolic + " mmHg"], ["Lower", m.diastolic + " mmHg"], ["Blood pressure medicine", m.bp_medicine ? "Yes" : "No"]]), change] : nothing("measurements")));
  if (key === "body") return openSheet("Weight and waist", ...(m ? [table([["Height", m.height_cm + " cm"], ["Weight", m.weight_kg + " kg"], ["Body mass index", bmi(m).toFixed(1)], ["Waist", m.waist_cm + " cm"], ["Smokes now", m.smoker ? "Yes" : "No"]]), change] : nothing("measurements")));
  const extra = v.lab.find(x => x.name === "hba1c");
  if (key === "blood" && extra) return openSheet("Blood test, HbA1c", table([[day(extra.taken_on), extra.value.toFixed(1) + "%"]]),
    h("p", { className: "hint" }, "Diabetes is already diagnosed, so this result does not change the route. The doctor uses it for the decision."));
  if (key === "blood") return openSheet("Blood test, HbA1c", ...(v.blood_tests.length ? [table(v.blood_tests.map((t, i) => [`Test ${i + 1}` + (v.blood_dates[i] ? ", " + day(v.blood_dates[i]) : ""), t.toFixed(1) + "%"])),
    h("p", { className: "hint" }, "HbA1c shows the average blood sugar of the last two or three months. From 5.7% to 6.4% is prediabetes, 6.5% or more is a sign of diabetes and must be confirmed."),
    v.is_latest && r.current === "blood" && h("button", { className: "main", onclick: FORMS.blood }, "Enter the second test")] : nothing("blood")));
  if (!v.risk) return openSheet("Raised blood sugar", h("p", {}, r.steps.risk === "skipped"
    ? (v.diabetes_known ? "Diabetes is already diagnosed, so the risk is not calculated." : "The risk model is only for people from 20 years.") : "The risk is calculated after the measurements."));
  const top = Math.max(...v.risk.factors.map(f => Math.abs(f.effect)), 0.01);
  openSheet("Raised blood sugar: " + percent(v.risk.probability),
    h("p", {}, v.risk.high ? "The risk is raised. A blood test is advised." : "The risk is low. A blood test is not advised at this visit."),
    h("div", { className: "effects" }, v.risk.factors.map(f => h("div", { className: f.effect >= 0 ? "up" : "down", style: `--w:${Math.abs(f.effect) / top * 50}%` },
      h("span", {}, f.name), h("span", {}, Math.abs(f.effect) < 0.05 ? "almost no effect" : f.effect > 0 ? "raises" : "lowers"), h("i")))),
    h("p", { className: "hint" }, `Each factor is compared with the average person of the training data. A blood test is advised from ${percent(v.risk.threshold)}. The model says that blood sugar may be raised now, it does not predict the future. It was trained on data from the USA. Version ${v.risk.model_version}.`), change);
}
function eyeDetails(key) {
  const v = patient.visit, e = v.eyes[key], g = e && finalGrade(key), canAdd = v.is_latest && (v.route.current === "eyes" || (e && v.route.current === "doctor"));
  if (!e) return openSheet(EYES[key], h("p", {}, v.route.steps.eyes === "skipped" ? "The photo is not needed at this visit." : "There is no photo yet."),
    canAdd && h("button", { className: "main", onclick: FORMS.eyes }, ACTIONS.eyes));
  const image = h("img", { className: "photo", src: imageUrl(key, "image"), alt: "Photo of the retina, " + EYES[key] });
  const buttons = [["image", "Photo"], ["heatmap", "Heatmap"]].map(([kind, name]) => h("button", { "aria-pressed": String(kind === "image"), onclick: ev => {
    image.src = imageUrl(key, kind);
    image.alt = (kind === "image" ? "Photo of the retina, " : "Heatmap over the photo, ") + EYES[key];
    ev.target.parentNode.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b === ev.target)));
  } }, name));
  openSheet(`${EYES[key]}: grade ${g}`,
    h("div", {}, !e.warnings.length && h("div", { className: "switch" }, buttons), image),
    v.decision && h("p", {}, e.grade === g ? "The doctor confirmed the AI grade." : `The doctor changed the grade. The AI grade was ${e.grade}.`),
    h("p", { className: e.referable_flag ? "warn" : "", style: "margin:0" }, e.referable_flag ? "AI flag: grade 2 or higher. An eye doctor should look at this photo." : "AI flag: not raised."),
    h("div", { className: "bars" }, e.probabilities.map((x, i) => h("div", { className: i === e.grade ? "on" : "", style: `--w:${x * 100}%` }, h("span", {}, `${i} ${GRADES[i]}`), h("span", {}, percent(x)), h("i")))),
    e.warnings.map(w => h("p", { className: "hint" }, w)),
    h("p", { className: "hint" }, `The heatmap shows where the model looked. It does not mark the disease. Version ${e.model_version}.`),
    canAdd && h("button", { onclick: FORMS.eyes }, "Replace a photo"));
}

/* One button for every photo: the server finds out what is on it. Nothing is saved until a person confirms. */
const dateField = value => field("Date when the blood was taken", h("input", { type: "date", name: "taken", required: true, max: today(), value: value || "" }));
function addPhoto() {
  const error = h("div", { className: "error", role: "alert" }), status = h("p", { "aria-live": "polite" });
  const choose = (title, note, props) => h("div", { className: "drop plain" },
    h("label", { htmlFor: props.id }, h("b", {}, title), h("span", {}, note)),
    h("input", { type: "file", ...props, onchange: async e => {
      const file = e.target.files[0], inputs = sheet.querySelectorAll("input");
      if (!file) return;
      error.textContent = "";
      status.textContent = "Reading the photo...";
      inputs.forEach(i => i.disabled = true);
      try {
        const body = new FormData();
        body.append("image", await shrink(file), "photo");
        showFound(await api(url(patient.code) + "/read-photo", "POST", body), file, e.target.id === "camera");
      } catch (x) { error.textContent = x.message; }
      status.textContent = "";
      inputs.forEach(i => { i.disabled = false; i.value = ""; });
    } }));
  openSheet("Add photo", h("p", { className: "hint" }, "A printed lab sheet or a photo from an eye camera. The system finds out what it is."),
    matchMedia("(pointer: coarse)").matches && choose("Take a photo", "Put the sheet on a flat table, without shadows", { id: "camera", accept: "image/jpeg,image/png", capture: "environment" }),
    choose("Choose a file", "JPG, PNG or PDF", { id: "file", accept: "image/jpeg,image/png,application/pdf" }), status, error);
}
// Text stays readable at 3000 pixels, and a smaller photo is sent faster. The original is used only for the eyes.
async function shrink(file) {
  if (!file.type.startsWith("image/")) return file;
  try {
    const picture = await createImageBitmap(file), k = Math.min(1, 3000 / Math.max(picture.width, picture.height));
    if (k === 1) return file;
    const canvas = h("canvas", { width: Math.round(picture.width * k), height: Math.round(picture.height * k) });
    canvas.getContext("2d").drawImage(picture, 0, 0, canvas.width, canvas.height);
    return await new Promise(done => canvas.toBlob(done, "image/jpeg", 0.92));
  } catch { return file; }
}
function showFound(found, file, fromCamera) {
  const again = h("button", { className: "main", onclick: addPhoto }, "Take another photo");
  if (found.kind === "lab") return labForm(found);
  if (found.kind === "eye") return whichEye(file);
  if (found.kind === "blurred") return openSheet("The photo is not sharp", h("p", {}, "The numbers can be read wrong, so nothing was filled in. Hold the phone still, come closer and take the photo again."), again);
  openSheet("Nothing was found", h("p", {}, "This is not a printed lab sheet or a photo of the retina. Nothing was saved."),
    fromCamera && h("p", { className: "hint" }, "A phone cannot take a photo of the retina without a special lens. Use the file from the eye camera."), again);
}
function whichEye(file) {
  if (patient.visit.route.current !== "eyes" && !(patient.visit.route.current === "doctor" && Object.keys(patient.visit.eyes).length))
    return openSheet("Photo of the retina", h("p", {}, "The eyes are not checked at this step. " + patient.visit.route.reason));
  const error = h("div", { className: "error", role: "alert" }), picture = h("img", { className: "photo", src: URL.createObjectURL(file), alt: "The chosen photo" });
  picture.onload = () => URL.revokeObjectURL(picture.src);
  openSheet("Which eye is it?", picture, h("p", { className: "hint" }, "The system cannot see which eye it is."),
    h("div", { className: "two" }, Object.entries(EYES).map(([key, name]) => h("button", { onclick: async e => {
      const body = new FormData(), buttons = e.target.parentNode.querySelectorAll("button");
      body.append("image", file);
      error.textContent = "";
      buttons.forEach(b => b.disabled = true);
      try { update(await api(`${url(patient.code)}/eyes/${key}`, "PUT", body)); FORMS.eyes(); }
      catch (x) { error.textContent = x.message; buttons.forEach(b => b.disabled = false); }
    } }, name))), error);
}
function labForm(found) {
  const mark = h("i"), inner = h("div", { className: "paper-in" }, h("img", { src: "data:image/jpeg;base64," + found.image, alt: "Part of the lab sheet with the results" }), mark);
  const paper = h("div", { className: "paper" }, inner);
  // Moves the sheet so that the number of the chosen field is in the middle.
  const show = x => {
    mark.style.top = x.top * 100 + "%";
    mark.style.height = (x.bottom - x.top) * 100 + "%";
    const move = (box, all, at) => Math.min(0, Math.max(box - all, box / 2 - at * all));
    inner.style.transform = `translate(${move(paper.clientWidth, inner.offsetWidth, x.x)}px, ${move(paper.clientHeight, inner.offsetHeight, (x.top + x.bottom) / 2)}px)`;
  };
  const read = text => text.trim() === "" ? null : Number(text.trim().replace(",", "."));
  const rows = found.values.map(x => {
    const input = h("input", { name: x.name, inputMode: "decimal", autocomplete: "off", value: x.value ?? "", className: x.value === null ? "unread" : "", onfocus: () => show(x) });
    return field(x.label, input, x.unit + (x.low !== null || x.high !== null ? ", range " + rangeText(x) : "") + (x.value === null ? ". Not read, type it or leave it empty." : ""));
  });
  const whole = h("button", { type: "button", "aria-pressed": "false", onclick: () => {
    const on = paper.classList.toggle("whole");
    whole.setAttribute("aria-pressed", String(on));
    if (on) inner.style.transform = ""; else show(found.values[0]);
  } }, "Whole sheet");
  openSheet("Check the numbers", found.warnings.map(w => h("p", { className: "warn" }, w)), h("div", { className: "paper-box" }, paper, whole),
    patient.visit.route.current === "blood" && !found.values.some(x => x.name === "hba1c") && h("p", { className: "hint" }, "There is no HbA1c on this sheet, so the blood test step stays open."),
    form("The numbers are correct", [h("div", { className: "two" }, rows), dateField(found.taken_on)], async f => {
      const values = [];
      for (const x of found.values) {
        const value = read(f[x.name].value);
        if (value === null) continue;
        if (!(value >= x.min && value <= x.max)) { f[x.name].focus(); throw new Error(`${x.label}: type a number from ${x.min} to ${x.max}.`); }
        values.push({ name: x.name, value, low: x.low, high: x.high });
      }
      if (!values.length) throw new Error("Type at least one number.");
      update(await api(url(patient.code) + "/lab-sheet", "POST", { taken_on: f.taken.value, values }));
      sheet.close();
    }));
  inner.querySelector("img").onload = () => show(found.values[0]);
}

/* Phones and tablets */
const ROLES = { nurse: "Nurse", laboratory: "Laboratory", photo: "Photo room", doctor: "Doctor" };
async function connect() {
  me = await devices("");
  if (!me.lan) return openSheet("Connect a phone or a tablet", h("p", {}, "Phones are switched off now. The service answers only to this computer."),
    h("p", { className: "hint" }, "To switch them on, start the service with DR_LAN=1 and --host 0.0.0.0. The steps are in README."));
  const place = h("div", { className: "code" });
  openSheet("Connect a phone or a tablet", form("Show the code", [
    field("Who will use it", h("select", { name: "role" }, Object.entries(ROLES).map(([k, n]) => h("option", { value: k }, n))), "Only the doctor can make a decision and delete a card.")
  ], async f => {
    const code = await devices("/invite", "POST", { role: f.role.value });
    place.replaceChildren(...[code.qr && h("img", { src: "data:image/png;base64," + code.qr, alt: "QR code with the link" }),
      h("p", {}, `Scan it with the camera. The code works once, for ${code.minutes} minutes.`), h("p", { className: "hint" }, "Both devices must be in the same network. Use your own hotspot, not public Wi-Fi: the connection is not encrypted."),
      h("p", { className: "hint link" }, code.link)].filter(Boolean));
  }), place, me.devices.length > 0 && h("div", { className: "connected" }, h("h3", {}, "Connected"), me.devices.map(d =>
    h("div", {}, h("span", {}, ROLES[d.role]), h("button", { onclick: () => devices("/" + d.id, "DELETE").then(connect) }, "Disconnect")))));
}

/* Forms of the steps */
const FORMS = {
  measurements() {
    const m = patient.visit.measurements || {};
    openSheet("Measurements", form("Save", [
      h("div", { className: "two" }, field("Upper pressure", number("systolic", 60, 260, m.systolic), "mmHg"), field("Lower pressure", number("diastolic", 30, 160, m.diastolic), "mmHg"),
        field("Height", number("height", 100, 230, m.height_cm, 0.1), "cm"), field("Weight", number("weight", 25, 300, m.weight_kg, 0.1), "kg"), field("Waist", number("waist", 40, 200, m.waist_cm, 0.1), "cm")),
      h("div", {}, check("medicine", "Takes blood pressure medicine", m.bp_medicine), check("smoker", "Smokes now", m.smoker))
    ], async f => {
      update(await api(url(patient.code) + "/measurements", "PUT", { systolic: +f.systolic.value, diastolic: +f.diastolic.value, height_cm: +f.height.value,
        weight_kg: +f.weight.value, waist_cm: +f.waist.value, bp_medicine: f.medicine.checked, smoker: f.smoker.checked }));
      sheet.close();
    }));
  },
  blood() {
    const second = patient.visit.blood_tests.length > 0;
    openSheet(second ? "Second blood test" : "Blood test", second && h("p", {}, `The first result is ${patient.visit.blood_tests[0].toFixed(1)}%. One high value must be confirmed.`),
      h("button", { onclick: addPhoto }, "Read from a photo or PDF"),
      form("Save", [field("HbA1c", number("hba1c", 3, 20, null, 0.1), "Percent, from the laboratory. Check it, a saved value cannot be changed."), dateField()], async f => {
        update(await api(url(patient.code) + "/blood-tests", "POST", { hba1c: +f.hba1c.value, taken_on: f.taken.value }));
        sheet.close();
      }));
  },
  eyes() {
    const error = h("div", { className: "error", role: "alert" });
    const drop = key => {
      const e = patient.visit.eyes[key], text = h("span", {}, e ? `Grade ${e.grade}, ${GRADES[e.grade]}. Choose a file to replace it.` : "Choose a JPG or PNG file or drop it here");
      return h("div", { className: "drop" }, e ? h("img", { className: "retina", src: imageUrl(key, "image"), alt: "" }) : h("i", { className: "retina none" }),
        h("label", { htmlFor: "file-" + key }, h("b", {}, EYES[key]), text),
        h("input", { type: "file", id: "file-" + key, accept: "image/jpeg,image/png", onchange: async ev => {
          const body = new FormData(), inputs = sheet.querySelectorAll("input");
          if (!ev.target.files[0]) return;
          body.append("image", ev.target.files[0]);
          error.textContent = "";
          text.textContent = "Processing...";
          inputs.forEach(i => i.disabled = true);
          try { update(await api(`${url(patient.code)}/eyes/${key}`, "PUT", body)); FORMS.eyes(); }
          catch (x) { FORMS.eyes(); sheet.querySelector(".error").textContent = x.message; }
        } }));
    };
    openSheet("Eye photos", h("p", { className: "hint" }, "Check the side before you choose a file. The system cannot see which eye it is."), drop("OD"), drop("OS"), error,
      Object.keys(patient.visit.eyes).length === 2 && h("button", { className: "main", onclick: () => sheet.close() }, "Done"));
  },
  doctor() {
    const v = patient.visit, eyes = Object.keys(EYES).filter(k => v.eyes[k]);
    const grade = k => field(EYES[k], h("select", { name: k, required: true }, h("option", { value: "" }, "Choose"),
      GRADES.map((n, i) => h("option", { value: i }, `${i} ${n}`))), `AI grade: ${v.eyes[k].grade}, ${GRADES[v.eyes[k].grade]}`);
    openSheet("Decision of the doctor", form("Save decision", [
      eyes.map(grade),
      check("diabetes", v.diabetes_known ? "Diabetes is diagnosed (before this visit)" : "I diagnose diabetes", v.diabetes_known, v.diabetes_known),
      field("What is next", h("textarea", { name: "next", required: true, maxLength: 300 }), "For example, a visit to an eye doctor and the date. No names.")
    ], async f => {
      update(await api(url(patient.code) + "/decision", "POST", { diabetes: f.diabetes.checked, grade_od: f.OD ? +f.OD.value : null, grade_os: f.OS ? +f.OS.value : null, next_step: f.next.value }));
      sheet.close();
    }));
  }
};
function removePatient() {
  const code = patient.code;
  openSheet("Delete the card " + code + "?", h("p", {}, "All visits, photos and results of this patient are deleted. This cannot be undone."),
    form("Delete", [], async () => { await api(url(code), "DELETE"); sheet.close(); location.hash = "#/"; }));
  sheet.querySelector("form button").className = "danger";
}

function fail(e) {
  main.replaceChildren(h("a", { className: "back", href: "#/" }, "All patients"), h("div", { className: "error", role: "alert" }, e.message));
}
function go() {
  if (sheet.open) sheet.close();
  const code = location.hash.match(/^#\/patient\/(.+)$/)?.[1];
  (code ? showPatient(decodeURIComponent(code)) : showList()).catch(fail).then(() => { main.focus(); scrollTo(0, 0); });
}
addEventListener("hashchange", go);
devices("").then(found => {
  me = found;
  filter = { nurse: "measurements", laboratory: "blood", photo: "eyes", doctor: "doctor" }[me.role] || "all";
  if (me.role === "computer") document.querySelector("nav").append(h("button", { onclick: () => connect().catch(fail) }, "Connect a phone"));
  go();
}).catch(fail);
