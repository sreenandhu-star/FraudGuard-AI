document.addEventListener("DOMContentLoaded", () => {
  let page = 1;
  let totalPages = 1;
  const msgBox = document.getElementById("alertsMsg");

  const showMsg = (msg, ok = true) => {
    msgBox.textContent = msg;
    msgBox.className = "alert " + (ok ? "alert-success" : "alert-error");
  };

  function statusLabel(s) {
    if (s === "confirmed_fraud") return `<span class="badge badge-fraud">Confirmed Fraud</span>`;
    if (s === "false_positive") return `<span class="badge badge-legit">Cleared</span>`;
    return `<span class="badge badge-medium">Pending</span>`;
  }

  async function loadAlerts() {
    const body = document.getElementById("alertsQueueBody");
    const params = new URLSearchParams({ page: String(page), per_page: "20" });
    const risk = document.getElementById("alRiskFilter").value;
    const rev = document.getElementById("alStatusFilter").value;
    if (risk) params.set("risk", risk);
    if (rev) params.set("review_status", rev);

    try {
      const data = await apiFetch(`/api/alerts?${params.toString()}`);
      const s = data.summary;
      document.getElementById("alHigh").textContent = s.high;
      document.getElementById("alMedium").textContent = s.medium;
      document.getElementById("alPending").textContent = s.pending;
      document.getElementById("alReviewed").textContent = `${s.confirmed_fraud} / ${s.false_positive}`;

      totalPages = Math.max(data.pages || 1, 1);
      document.getElementById("alPageInfo").textContent = `Page ${data.page} of ${totalPages} (${data.total} alerts)`;
      document.getElementById("alPrevBtn").disabled = data.page <= 1;
      document.getElementById("alNextBtn").disabled = data.page >= totalPages;

      body.innerHTML = data.items.length
        ? data.items
            .map(
              (t) => `<tr>
                <td><a href="/transaction/${encodeURIComponent(t.transaction_id)}">${escapeHtml(t.transaction_id)}</a></td>
                <td>$${Number(t.transaction_amount).toFixed(2)}</td>
                <td>${predBadge(t.prediction, t.risk_level)}</td>
                <td>${t.fraud_probability_pct}%</td>
                <td>${riskBadge(t.risk_level)}</td>
                <td>${statusLabel(t.review_status)}</td>
                <td style="display:flex;gap:6px;flex-wrap:wrap;">
                  <a class="btn btn-ghost btn-sm" href="/transaction/${encodeURIComponent(t.transaction_id)}">Inspect</a>
                  <button class="btn btn-danger btn-sm" data-rev="confirmed_fraud" data-id="${escapeHtml(t.transaction_id)}">Confirm</button>
                  <button class="btn btn-success btn-sm" data-rev="false_positive" data-id="${escapeHtml(t.transaction_id)}">Clear</button>
                </td>
              </tr>`
            )
            .join("")
        : `<tr><td colspan="7" class="muted">No matching alerts found.</td></tr>`;

      body.querySelectorAll("[data-rev]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = btn.getAttribute("data-id");
          const status = btn.getAttribute("data-rev");
          try {
            await apiFetch(`/api/alerts/${encodeURIComponent(id)}/review`, {
              method: "PUT",
              body: JSON.stringify({ review_status: status }),
            });
            showMsg(`Updated ${id} to ${status.replace("_", " ")}`, true);
            loadAlerts();
          } catch (err) {
            showMsg(err.message, false);
          }
        });
      });
    } catch (err) {
      body.innerHTML = `<tr><td colspan="7" class="muted">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  document.querySelectorAll("#alertQuickChips .chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#alertQuickChips .chip-btn").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      document.getElementById("alRiskFilter").value = chip.getAttribute("data-risk");
      document.getElementById("alStatusFilter").value = chip.getAttribute("data-rev");
      page = 1;
      loadAlerts();
    });
  });

  document.getElementById("alApplyBtn").addEventListener("click", () => {
    page = 1;
    loadAlerts();
  });
  document.getElementById("alPrevBtn").addEventListener("click", () => {
    if (page > 1) {
      page -= 1;
      loadAlerts();
    }
  });
  document.getElementById("alNextBtn").addEventListener("click", () => {
    if (page < totalPages) {
      page += 1;
      loadAlerts();
    }
  });

  loadAlerts();
});
