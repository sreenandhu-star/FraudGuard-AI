document.addEventListener("DOMContentLoaded", () => {
  const alertBox = document.getElementById("batchAlert");
  const batchBtn = document.getElementById("batchBtn");
  const batchBtnText = document.getElementById("batchBtnText");
  const batchSpinner = document.getElementById("batchSpinner");
  const downloadBtn = document.getElementById("downloadBatchBtn");
  let lastBatchFile = null;

  const showError = (msg) => {
    alertBox.textContent = msg;
    alertBox.classList.remove("hidden");
  };
  const clearError = () => alertBox.classList.add("hidden");

  document.getElementById("batchForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    const fileInput = document.getElementById("batchFile");
    if (!fileInput.files.length) return;
    lastBatchFile = fileInput.files[0];

    const fd = new FormData();
    fd.append("file", lastBatchFile);

    batchBtn.disabled = true;
    batchBtnText.textContent = "Scoring...";
    batchSpinner.classList.remove("hidden");

    try {
      const data = await apiFetch("/api/prediction/batch", {
        method: "POST",
        body: fd,
      });
      document.getElementById("batchSummary").textContent = `Processed ${data.count} transactions and saved to history.`;
      document.getElementById("batchBody").innerHTML = data.results
        .slice(0, 50)
        .map(
          (r) => `<tr>
            <td><a href="/transaction/${encodeURIComponent(r.transaction_id)}">${escapeHtml(r.transaction_id)}</a></td>
            <td>$${Number(r.transaction_amount).toFixed(2)}</td>
            <td>${predBadge(r.prediction, r.risk_level)}</td>
            <td>${r.fraud_probability_pct}%</td>
            <td>${r.confidence_pct ?? r.fraud_probability_pct}%</td>
            <td>${riskBadge(r.risk_level)}</td>
          </tr>`
        )
        .join("");
      document.getElementById("batchTableCard").classList.remove("hidden");
      downloadBtn.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    } finally {
      batchBtn.disabled = false;
      batchBtnText.textContent = "Run Batch Prediction";
      batchSpinner.classList.add("hidden");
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
