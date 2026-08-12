// ---------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".module").forEach((m) => m.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("module-" + btn.dataset.module).classList.add("active");
  });
});

// ---------------------------------------------------------------------
// Status chip helper
// ---------------------------------------------------------------------
function setStatus(state, text) {
  const chip = document.querySelector(".status-chip");
  chip.dataset.state = state;
  chip.textContent = text;
}

async function callApi(endpoint, payload) {
  setStatus("busy", "⊢ reasoning…");
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      setStatus("bad", "⊥ error");
      throw new Error(data.error || "Unknown error.");
    }
    setStatus("ok", "⊢ done");
    return data;
  } catch (err) {
    setStatus("bad", "⊥ error");
    throw err;
  }
}

function errorBox(message) {
  return `<div class="error-box">⊥ ${escapeHtml(message)}</div>`;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function splitLines(text) {
  return text.split("\n").map((l) => l.trim()).filter((l) => l.length > 0);
}

// ---------------------------------------------------------------------
// 01 Truth Table
// ---------------------------------------------------------------------
async function runTruthTable() {
  const formula = document.getElementById("tt-formula").value;
  const out = document.getElementById("tt-result");
  try {
    const data = await callApi("/api/truthtable", { formula });
    let verdict = "neutral", label = "Contingent";
    if (data.tautology) { verdict = "good"; label = "Tautology — always true"; }
    else if (data.contradiction) { verdict = "bad"; label = "Contradiction — always false"; }
    else { label = "Contingent — sometimes true, sometimes false"; }

    let html = `<div class="verdict ${verdict}">⊢ ${label}</div>`;
    html += `<div class="result-normalized">Parsed as: <b>${escapeHtml(data.normalized)}</b></div>`;
    html += `<table class="tt-table"><thead><tr>`;
    data.variables.forEach((v) => (html += `<th>${escapeHtml(v)}</th>`));
    html += `<th>${escapeHtml(data.normalized)}</th></tr></thead><tbody>`;
    data.rows.forEach((row) => {
      html += "<tr>";
      data.variables.forEach((v) => {
        const val = row.assignment[v];
        html += `<td class="${val ? "true-cell" : "false-cell"}">${val ? "T" : "F"}</td>`;
      });
      html += `<td class="${row.value ? "true-cell" : "false-cell"}">${row.value ? "T" : "F"}</td></tr>`;
    });
    html += "</tbody></table>";
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 02 Equivalence
// ---------------------------------------------------------------------
async function runEquivalence() {
  const formula1 = document.getElementById("eq-formula1").value;
  const formula2 = document.getElementById("eq-formula2").value;
  const out = document.getElementById("eq-result");
  try {
    const data = await callApi("/api/equivalence", { formula1, formula2 });
    const verdict = data.equivalent ? "good" : "bad";
    const label = data.equivalent
      ? "Equivalent — identical truth values on every row"
      : "Not equivalent";
    let html = `<div class="verdict ${verdict}">⊢ ${label}</div>`;
    html += `<div class="result-normalized">A: <b>${escapeHtml(data.normalized1)}</b> &nbsp;|&nbsp; B: <b>${escapeHtml(data.normalized2)}</b></div>`;
    if (!data.equivalent && data.counterexample) {
      html += `<div class="section-label">Counterexample</div>`;
      Object.entries(data.counterexample).forEach(([k, v]) => {
        html += `<span class="assign-pill">${escapeHtml(k)} = <b>${v ? "T" : "F"}</b></span>`;
      });
    }
    html += `<table class="tt-table" style="margin-top:18px;"><thead><tr>`;
    data.variables.forEach((v) => (html += `<th>${escapeHtml(v)}</th>`));
    html += `<th>A</th><th>B</th><th>match</th></tr></thead><tbody>`;
    data.rows.forEach((row) => {
      html += `<tr class="${row.match ? "" : "mismatch"}">`;
      data.variables.forEach((v) => {
        const val = row.assignment[v];
        html += `<td class="${val ? "true-cell" : "false-cell"}">${val ? "T" : "F"}</td>`;
      });
      html += `<td class="${row.value1 ? "true-cell" : "false-cell"}">${row.value1 ? "T" : "F"}</td>`;
      html += `<td class="${row.value2 ? "true-cell" : "false-cell"}">${row.value2 ? "T" : "F"}</td>`;
      html += `<td>${row.match ? "✓" : "✕"}</td></tr>`;
    });
    html += "</tbody></table>";
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 03 CNF
// ---------------------------------------------------------------------
async function runCNF() {
  const formula = document.getElementById("cnf-formula").value;
  const out = document.getElementById("cnf-result");
  try {
    const data = await callApi("/api/cnf", { formula });
    let html = `<div class="verdict neutral">⊢ Converted to Conjunctive Normal Form</div>`;
    html += `<div class="result-normalized">Original: <b>${escapeHtml(data.normalized)}</b></div>`;
    html += `<div class="section-label">CNF (formula form)</div>`;
    html += `<div class="clause-list">${escapeHtml(data.cnf)}</div>`;
    html += `<div class="section-label">CNF (clause set)</div>`;
    html += `<div class="clause-list">${escapeHtml(data.clauses_conjunction)}</div>`;
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 04 Resolution
// ---------------------------------------------------------------------
async function runResolution() {
  const premises = splitLines(document.getElementById("res-premises").value);
  const conclusion = document.getElementById("res-conclusion").value;
  const out = document.getElementById("res-result");
  try {
    const data = await callApi("/api/resolution", { premises, conclusion });
    const verdictClass = data.result === "Valid" ? "good" : data.result === "Unsatisfiable" ? "bad" : "neutral";
    let html = `<div class="verdict ${verdictClass}">⊢ ${data.result}</div>`;
    html += `<div class="result-normalized">${escapeHtml(data.explanation)}</div>`;
    html += `<div class="section-label">Premise clauses</div>`;
    html += `<div class="clause-list">${escapeHtml(data.premise_clauses.join("\n") || "(none)")}</div>`;
    if (data.negated_conclusion) {
      html += `<div class="section-label">Negated conclusion</div>`;
      html += `<div class="clause-list">${escapeHtml(data.negated_conclusion)}\n${escapeHtml((data.negated_conclusion_clauses || []).join("\n"))}</div>`;
    }
    html += `<div class="section-label">Resolution trace</div>`;
    html += `<ul class="trace-list">${data.trace.map((t) => `<li>${escapeHtml(t)}</li>`).join("") || "<li>(no steps needed)</li>"}</ul>`;
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 05 SAT
// ---------------------------------------------------------------------
async function runSAT() {
  const formula = document.getElementById("sat-formula").value;
  const out = document.getElementById("sat-result");
  try {
    const data = await callApi("/api/sat", { formula });
    const verdict = data.satisfiable ? "good" : "bad";
    const label = data.satisfiable ? "Satisfiable" : "Unsatisfiable";
    let html = `<div class="verdict ${verdict}">⊢ ${label}</div>`;
    html += `<div class="result-normalized">Parsed as: <b>${escapeHtml(data.normalized)}</b></div>`;
    if (data.satisfiable) {
      html += `<div class="section-label">Satisfying assignment</div>`;
      Object.entries(data.assignment).forEach(([k, v]) => {
        html += `<span class="assign-pill">${escapeHtml(k)} = <b>${v ? "T" : "F"}</b></span>`;
      });
    }
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 06 Predicate translator
// ---------------------------------------------------------------------
async function runPredicate() {
  const sentence = document.getElementById("pred-sentence").value;
  const out = document.getElementById("pred-result");
  try {
    const data = await callApi("/api/predicate", { sentence });
    let html = `<div class="verdict neutral">⊢ Translated</div>`;
    html += `<div class="clause-list">${escapeHtml(data.translation)}</div>`;
    html += `<div class="result-normalized">${escapeHtml(data.explanation)}</div>`;
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// ---------------------------------------------------------------------
// 07 Proof assistant
// ---------------------------------------------------------------------
async function runProof() {
  const premises = splitLines(document.getElementById("proof-premises").value);
  const conclusion = document.getElementById("proof-conclusion").value;
  const method = document.getElementById("proof-method").value;
  const out = document.getElementById("proof-result");
  try {
    const data = await callApi("/api/proof", { premises, conclusion, method });
    const verdictClass = String(data.result).startsWith("Valid") ? "good" : "bad";
    let html = `<div class="verdict ${verdictClass}">⊢ ${escapeHtml(data.method)} — ${escapeHtml(data.result)}</div>`;
    html += `<div class="section-label">Proof steps</div>`;
    html += `<ul class="trace-list">${data.steps.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>`;
    out.innerHTML = html;
  } catch (err) {
    out.innerHTML = errorBox(err.message);
  }
}

// run the default example so the page never looks empty
window.addEventListener("DOMContentLoaded", runTruthTable);
