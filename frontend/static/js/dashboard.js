document.addEventListener("DOMContentLoaded", async () => {
  try {
    const data = await apiFetch("/api/dashboard/stats");
    animateNumber(document.getElementById("kpiTotal"), data.total);
    animateNumber(document.getElementById("kpiLegit"), data.legit);
    animateNumber(document.getElementById("kpiSuspicious"), data.suspicious);
    animateNumber(document.getElementById("kpiFraud"), data.fraud);
    document.getElementById("kpiRate").textContent = `${data.fraud_rate_pct}%`;

    if (typeof Chart !== "undefined") {
      const ctx = document.getElementById("dashRiskChart");
      if (ctx) {
        new Chart(ctx, {
          type: "doughnut",
          data: {
            labels: ["Legitimate", "Suspicious", "Fraudulent"],
            datasets: [{
              data: [data.legit, data.suspicious, data.fraud],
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
      }
    }

    const recentBody = document.getElementById("recentBody");
    recentBody.innerHTML = data.recent.length
      ? data.recent
          .map(
            (t) => `<tr>
              <td><a href="/transaction/${encodeURIComponent(t.transaction_id)}">${escapeHtml(t.transaction_id)}</a></td>
              <td>$${Number(t.transaction_amount).toFixed(2)}</td>
              <td>${predBadge(t.prediction, t.risk_level)}</td>
              <td>${t.confidence_pct ?? t.fraud_probability_pct}%</td>
              <td>${riskBadge(t.risk_level)}</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">No transactions analyzed yet. Click CHECK TRANSACTION above to start.</td></tr>`;

    const alertsBody = document.getElementById("alertsBody");
    alertsBody.innerHTML = data.alerts.length
      ? data.alerts
          .map(
            (t) => `<tr>
              <td><a href="/transaction/${encodeURIComponent(t.transaction_id)}">${escapeHtml(t.transaction_id)}</a></td>
              <td>$${Number(t.transaction_amount).toFixed(2)}</td>
              <td>${predBadge(t.prediction, t.risk_level)}</td>
              <td>${t.confidence_pct ?? t.fraud_probability_pct}%</td>
              <td>${riskBadge(t.risk_level)}</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">No suspicious or high-risk alerts recorded.</td></tr>`;
  } catch (err) {
    console.error(err);
  }
});
