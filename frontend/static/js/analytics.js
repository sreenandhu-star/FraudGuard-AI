document.addEventListener("DOMContentLoaded", async () => {
  try {
    const [stats, modelInfo] = await Promise.all([
      apiFetch("/api/analytics/stats"),
      apiFetch("/api/analytics/model"),
    ]);

    document.getElementById("anaTotal").textContent = Number(stats.live.total).toLocaleString();
    document.getElementById("anaFraud").textContent = Number(stats.live.fraud).toLocaleString();
    document.getElementById("anaAmount").textContent = `$${Number(stats.live.total_amount).toLocaleString()}`;
    document.getElementById("anaFraudAmount").textContent = `$${Number(stats.live.fraud_amount).toLocaleString()}`;

    const chartOpts = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: "#FFFFFF", font: { family: "Inter" } } },
      },
      scales: {
        x: { ticks: { color: "#A1A1AA" }, grid: { color: "rgba(255, 255, 255, 0.08)" } },
        y: { ticks: { color: "#A1A1AA" }, grid: { color: "rgba(255, 255, 255, 0.08)" } },
      },
    };

    if (typeof Chart !== "undefined") {
      new Chart(document.getElementById("dailyChart"), {
        type: "line",
        data: {
          labels: stats.daily.map((d) => d.date),
          datasets: [
            { label: "Total", data: stats.daily.map((d) => d.count), borderColor: "#FACC15", backgroundColor: "rgba(250, 204, 21, 0.16)", fill: true, tension: 0.3 },
            { label: "Fraud", data: stats.daily.map((d) => d.fraud), borderColor: "#EF4444", backgroundColor: "rgba(239, 68, 68, 0.16)", fill: true, tension: 0.3 },
          ],
        },
        options: chartOpts,
      });

      const rb = stats.risk_breakdown;
      new Chart(document.getElementById("riskChart"), {
        type: "doughnut",
        data: {
          labels: ["Legitimate (LOW)", "Suspicious (MEDIUM)", "Fraudulent (HIGH)"],
          datasets: [{
            data: [rb.LOW, rb.MEDIUM, rb.HIGH],
            backgroundColor: ["#22C55E", "#FACC15", "#EF4444"],
            borderColor: "#121215",
            borderWidth: 2,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "65%",
          plugins: {
            legend: { labels: { color: "#FFFFFF", font: { family: "Inter" } } },
          },
        },
      });

      new Chart(document.getElementById("amountChart"), {
        type: "bar",
        data: {
          labels: stats.amount_dist.labels,
          datasets: [{ label: "Transactions", data: stats.amount_dist.values, backgroundColor: "#FACC15", borderRadius: 6 }],
        },
        options: chartOpts,
      });

      new Chart(document.getElementById("probChart"), {
        type: "bar",
        data: {
          labels: stats.prob_dist.labels,
          datasets: [{ label: "Count", data: stats.prob_dist.values, backgroundColor: "#FFFFFF", borderRadius: 6 }],
        },
        options: chartOpts,
      });
    }

    const box = document.getElementById("modelMetricsBox");
    if (modelInfo.metrics) {
      const m = modelInfo.metrics;
      if (m.Model) {
        document.getElementById("evalModelHeading").textContent = `Saved Model Evaluation — ${m.Model}`;
      }
      const items = [
        ["Accuracy", m.Accuracy],
        ["Precision", m.Precision],
        ["Recall", m.Recall],
        ["F1 Score", m.F1_Score],
        ["ROC-AUC", m.ROC_AUC],
      ].filter(([, v]) => typeof v === "number");

      box.innerHTML = `<div class="grid-4" style="grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));">
        ${items
          .map(
            ([label, val]) => `<div class="stat">
              <h3>${escapeHtml(label)}</h3>
              <p>${(val * 100).toFixed(2)}%</p>
            </div>`
          )
          .join("")}
      </div>`;
    } else {
      box.textContent = modelInfo.note || "No saved evaluation metrics found.";
    }

    const crBody = document.getElementById("classReportBody");
    if (modelInfo.classification_report && modelInfo.classification_report.length) {
      crBody.innerHTML = modelInfo.classification_report
        .map(
          (r) => `<tr>
            <td><strong>${escapeHtml(r.label)}</strong></td>
            <td>${(r.precision * 100).toFixed(2)}%</td>
            <td>${(r.recall * 100).toFixed(2)}%</td>
            <td>${(r.f1_score * 100).toFixed(2)}%</td>
            <td>${r.support}</td>
          </tr>`
        )
        .join("");
    } else {
      crBody.innerHTML = `<tr><td colspan="5" class="muted">No classification report available.</td></tr>`;
    }

    if (typeof Chart !== "undefined" && modelInfo.feature_importance && modelInfo.feature_importance.length) {
      new Chart(document.getElementById("featureChart"), {
        type: "bar",
        data: {
          labels: modelInfo.feature_importance.map((f) => f.feature),
          datasets: [{
            label: "Importance",
            data: modelInfo.feature_importance.map((f) => f.importance),
            backgroundColor: "#FACC15",
            borderRadius: 6,
          }],
        },
        options: {
          ...chartOpts,
          indexAxis: "y",
        },
      });
    }

    const plotsGrid = document.getElementById("evalPlotsGrid");
    if (modelInfo.plots && modelInfo.plots.length) {
      plotsGrid.innerHTML = modelInfo.plots
        .map(
          (p) => `<div class="card" style="padding: 16px;">
            <h3 style="font-size: .92rem; margin-bottom: 10px;">${escapeHtml(p.title)}</h3>
            <img src="${escapeHtml(p.url)}" alt="${escapeHtml(p.title)}" style="width: 100%; border-radius: 10px; border: 1px solid var(--border); background: #FFFFFF;" />
          </div>`
        )
        .join("");
    } else {
      document.getElementById("plotsCard").classList.add("hidden");
    }
  } catch (err) {
    console.error(err);
  }
});
