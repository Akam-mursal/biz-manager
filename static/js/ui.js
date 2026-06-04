// ---- UI helpers ----
let CURRENCY = "TSh";

function money(n) {
  n = Number(n || 0);
  return n.toLocaleString("en-US", { maximumFractionDigits: 2 }) + " " + CURRENCY;
}
function num(n) { return Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: 2 }); }
function esc(s) {
  if (s === null || s === undefined) return "";
  return String(s).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function today() { return new Date().toISOString().slice(0, 10); }

function toast(msg, type = "ok") {
  const t = document.createElement("div");
  t.className = "toast " + (type === "err" ? "err" : "ok");
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3200);
}

function statusTag(s) {
  return `<span class="tag ${esc(s)}">${esc(s)}</span>`;
}

// Modal: content is HTML string. onMount(modalEl) optional.
function modal(title, contentHTML, { wide = false, onMount = null } = {}) {
  closeModal();
  const bg = document.createElement("div");
  bg.className = "modal-bg";
  bg.innerHTML = `<div class="modal ${wide ? "wide" : ""}">
      <button class="close" data-close>&times;</button>
      <h3>${esc(title)}</h3>
      <div class="modal-body">${contentHTML}</div>
    </div>`;
  bg.addEventListener("click", (e) => {
    if (e.target === bg || e.target.hasAttribute("data-close")) closeModal();
  });
  document.body.appendChild(bg);
  if (onMount) onMount(bg.querySelector(".modal-body"));
  return bg;
}
function closeModal() {
  document.querySelectorAll(".modal-bg").forEach(m => m.remove());
}

// Build a form values object from a container's inputs (by name)
function formValues(container) {
  const out = {};
  container.querySelectorAll("[name]").forEach(el => {
    if (el.type === "checkbox") out[el.name] = el.checked;
    else if (el.type === "number") out[el.name] = el.value === "" ? null : Number(el.value);
    else out[el.name] = el.value;
  });
  return out;
}

function table(headers, rows, emptyMsg = "Hakuna taarifa bado") {
  if (!rows || rows.length === 0) return `<div class="empty">${esc(emptyMsg)}</div>`;
  const head = headers
    ? `<thead><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr></thead>`
    : "";
  return `<div class="table-wrap"><table>${head}<tbody>${rows.join("")}</tbody></table></div>`;
}

function kpi(label, value, cls = "", sub = "") {
  return `<div class="kpi ${cls}"><div class="label">${esc(label)}</div>
    <div class="value">${value}</div>${sub ? `<small>${esc(sub)}</small>` : ""}</div>`;
}
