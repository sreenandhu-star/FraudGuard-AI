document.addEventListener("DOMContentLoaded", async () => {
  const primaryGrid = document.getElementById("primaryFeaturesGrid");
  const featuresGrid = document.getElementById("featuresGrid");
  const modelWarning = document.getElementById("modelWarning");
  const predAlert = document.getElementById("predAlert");
  const singleResult = document.getElementById("singleResult");
  const predictBtn = document.getElementById("predictBtn");
  const predictBtnText = document.getElementById("predictBtnText");
  const predictSpinner = document.getElementById("predictSpinner");

  let featureNames = [];
  let lastBatchFile = null;

  const showError = (msg) => {
    predAlert.textContent = msg;
    predAlert.classList.remove("hidden");
  };
  const clearError = () => predAlert.classList.add("hidden");

  try {
    const metaResp = await fetch("/api/prediction/meta", { credentials: "same-origin" });
    const metaJson = await metaResp.json();
    if (!metaResp.ok || !metaJson.loaded) {
      modelWarning.textContent = metaJson.error || "Model not loaded. Place model/fraud_detection_model.pkl and restart.";
      modelWarning.classList.remove("hidden");
      featureNames = ["Time", ...Array.from({ length: 28 }, (_, i) => `V${i + 1}`), "Amount"];
    } else {
      featureNames = metaJson.meta.features;
    }
  } catch (err) {
    featureNames = ["Time", ...Array.from({ length: 28 }, (_, i) => `V${i + 1}`), "Amount"];
  }

  const primarySet = new Set(["Amount", "Time"]);
  const primaryCols = featureNames.filter((f) => primarySet.has(f));
  const pcaCols = featureNames.filter((f) => !primarySet.has(f));

  if (primaryGrid) {
    primaryGrid.innerHTML = primaryCols
      .map((f) => {
        const isAmt = f === "Amount";
        return `<div class="form-group" style="margin-bottom:0;">
          <label for="feat_${escapeHtml(f)}">${isAmt ? "Transaction Amount ($)" : "Time Elapsed (seconds)"}</label>
          <input class="input" id="feat_${escapeHtml(f)}" data-feature="${escapeHtml(f)}"
            type="number" step="any" ${isAmt ? 'min="0"' : ''} value="${isAmt ? '100' : '0'}"
            placeholder="${isAmt ? 'e.g. 149.62' : 'e.g. 406'}" required />
        </div>`;
      })
      .join("");
  }

  featuresGrid.innerHTML = pcaCols
    .map(
      (f) => `<div class="form-group" style="margin-bottom: 0;">
        <label for="feat_${escapeHtml(f)}">${escapeHtml(f)}</label>
        <input class="input" id="feat_${escapeHtml(f)}" data-feature="${escapeHtml(f)}" type="number" step="any" value="0" required />
      </div>`
    )
    .join("");

  document.getElementById("loadSampleBtn").addEventListener("click", async () => {
    clearError();
    try {
      const data = await apiFetch("/api/prediction/sample");
      Object.entries(data.sample).forEach(([k, v]) => {
        const el = document.querySelector(`[data-feature="${CSS.escape(k)}"]`);
        if (el) el.value = v;
      });
    } catch (err) {
      showError(err.message);
    }
  });

  function renderResultCard(data) {
    const r = data.result;
    const summary = data.summary || {};
    const factors = data.factors || [];
    const anomalies = data.anomalies || [];

    const riskClass =
      r.risk_level === "HIGH" ? "result-high" : r.risk_level === "MEDIUM" ? "result-medium" : "result-low";

    const factorsHtml = factors.length
      ? `<div style="margin-top: 16px;">
          <strong style="font-size:.9rem;color:var(--text)">Important Factors Influencing This Prediction</strong>
          <div class="factor-list">
            ${factors
              .map(
                (f) => `<div class="factor-item">
                  <div style="display:flex;justify-content:space-between;font-weight:700;">
                    <span>${escapeHtml(f.feature)} = ${f.value}</span>
                    <span style="color:${f.impact_pct >= 0 ? 'var(--danger)' : 'var(--success)'};">
                      ${f.impact_pct >= 0 ? '+' : ''}${f.impact_pct}%
                    </span>
                  </div>
                  <div class="muted" style="font-size:.78rem;">
                    Baseline mean: ${f.baseline_mean} (${escapeHtml(f.direction)})
                  </div>
                </div>`
              )
              .join("")}
          </div>
        </div>`
      : "";

    const anomaliesHtml = anomalies.length
      ? `<div class="alert alert-warning" style="margin-top:14px;margin-bottom:0;">
          <strong>Pattern &amp; Activity Signals:</strong>
          <ul style="margin:6px 0 0 18px;padding:0;">
            ${anomalies.map((a) => `<li>${escapeHtml(a)}</li>`).join("")}
          </ul>
        </div>`
      : "";

    singleResult.className = `result-banner ${riskClass}`;
    singleResult.innerHTML = `
      <div class="result-header">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
            ${predBadge(r.prediction, r.risk_level)}
            ${riskBadge(r.risk_level)}
            <span class="muted" style="font-size:.82rem;">ID: ${escapeHtml(r.transaction_id)}</span>
          </div>
          <h2 style="font-size:1.35rem;margin-bottom:4px;">${escapeHtml(summary.headline || r.status_label)}</h2>
          <p style="margin:0;font-size:.94rem;">${escapeHtml(summary.explanation || "")}</p>
        </div>
      </div>

      <div class="result-metrics">
        <div class="result-metric-box">
          <div class="muted" style="font-size:.75rem;text-transform:uppercase;">Transaction Amount</div>
          <div style="font-size:1.2rem;font-weight:800;">$${Number(r.transaction_amount).toFixed(2)}</div>
        </div>
        <div class="result-metric-box">
          <div class="muted" style="font-size:.75rem;text-transform:uppercase;">Fraud Probability</div>
          <div style="font-size:1.2rem;font-weight:800;">${r.fraud_probability_pct}%</div>
        </div>
        <div class="result-metric-box">
          <div class="muted" style="font-size:.75rem;text-transform:uppercase;">Model Confidence</div>
          <div style="font-size:1.2rem;font-weight:800;">${summary.confidence_pct ?? r.confidence_pct}%</div>
        </div>
      </div>

      ${anomaliesHtml}
      ${factorsHtml}

      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;">
        <button type="button" class="btn-primary" id="analyzeAnotherBtn">Analyze Another Transaction</button>
        <a href="/history" class="btn-ghost">View Transaction History</a>
      </div>
    `;
    singleResult.classList.remove("hidden");
    singleResult.scrollIntoView({ behavior: "smooth", block: "nearest" });

    document.getElementById("analyzeAnotherBtn").addEventListener("click", () => {
      singleResult.classList.add("hidden");
      document.getElementById("singleForm").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  document.getElementById("singleForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    const features = {};
    for (const f of featureNames) {
      const el = document.querySelector(`[data-feature="${CSS.escape(f)}"]`);
      const val = parseFloat(el ? el.value : "");
      if (!Number.isFinite(val)) {
        showError(`Please enter a valid numeric value for ${f}.`);
        return;
      }
      if (f === "Amount" && val < 0) {
        showError("Transaction Amount cannot be negative.");
        return;
      }
      features[f] = val;
    }

    predictBtn.disabled = true;
    predictBtnText.textContent = "Analyzing...";
    predictSpinner.classList.remove("hidden");

    try {
      const data = await apiFetch("/api/prediction/single", {
        method: "POST",
        body: JSON.stringify({ features }),
      });
      renderResultCard(data);
    } catch (err) {
      showError(err.message);
    } finally {
      predictBtn.disabled = false;
      predictBtnText.textContent = "ANALYZE TRANSACTION";
      predictSpinner.classList.add("hidden");
    }
  });

  const downloadBtn = document.getElementById("downloadBatchBtn");
  document.getElementById("batchForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    const fileInput = document.getElementById("batchFile");
    if (!fileInput.files.length) return;
    lastBatchFile = fileInput.files[0];

    const fd = new FormData();
    fd.append("file", lastBatchFile);

    try {
      const data = await apiFetch("/api/prediction/batch", {
        method: "POST",
        body: fd,
      });
      document.getElementById("batchSummary").textContent = `Processed ${data.count} transactions.`;
      document.getElementById("batchBody").innerHTML = data.results
        .slice(0, 50)
        .map(
          (r) => `<tr>
            <td>${escapeHtml(r.transaction_id)}</td>
            <td>$${Number(r.transaction_amount).toFixed(2)}</td>
            <td>${predBadge(r.prediction, r.risk_level)}</td>
            <td>${r.confidence_pct ?? r.fraud_probability_pct}%</td>
            <td>${riskBadge(r.risk_level)}</td>
          </tr>`
        )
        .join("");
      document.getElementById("batchTableWrap").classList.remove("hidden");
      downloadBtn.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    }
  });

  downloadBtn.addEventListener("click", async () => {
    if (!lastBatchFile) return;
    const fd = new FormData();
    fd.append("file", lastBatchFile);
    const resp = await fetch("/api/prediction/batch/download", {
      method: "POST",
      credentials: "same-origin",
      body: fd,
    });
    if (!resp.ok) {
      showError("Failed to download batch CSV");
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "batch_results.csv";
    a.click();
    URL.revokeObjectURL(url);
  });
});
