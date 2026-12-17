document.addEventListener("DOMContentLoaded", () => {
  let page = 1;
  let totalPages = 1;

  function buildParams(includePage = true) {
    const params = new URLSearchParams();
    const search = document.getElementById("searchInput").value.trim();
    const risk = document.getElementById("riskFilter").value;
    const pred = document.getElementById("predFilter").value;
    if (search) params.set("search", search);
    if (risk) params.set("risk", risk);
    if (pred) params.set("prediction", pred);
    if (includePage) {
      params.set("page", String(page));
      params.set("per_page", "20");
    }
    return params.toString();
  }

  async function loadHistory() {
    const body = document.getElementById("historyBody");
    try {
      const data = await apiFetch(`/api/history?${buildParams(true)}`);
      totalPages = Math.max(data.pages || 1, 1);
      document.getElementById("pageInfo").textContent = `Page ${data.page} of ${totalPages} (${data.total.toLocaleString()} total)`;
      document.getElementById("prevPageBtn").disabled = data.page <= 1;
      document.getElementById("nextPageBtn").disabled = data.page >= totalPages;

      body.innerHTML = data.items.length
        ? data.items
            .map(
              (t) => `<tr>
                <td><a href="/transaction/${encodeURIComponent(t.transaction_id)}">${escapeHtml(t.transaction_id)}</a></td>
                <td>$${Number(t.transaction_amount).toFixed(2)}</td>
                <td>${predBadge(t.prediction, t.risk_level)}</td>
                <td>${t.fraud_probability_pct}%</td>
                <td>${riskBadge(t.risk_level)}</td>
                <td>${escapeHtml(t.created_at.replace("T", " ").slice(0, 19))}</td>
                <td style="display:flex;gap:6px;flex-wrap:wrap;">
                  <a class="btn btn-ghost btn-sm" href="/transaction/${encodeURIComponent(t.transaction_id)}">Inspect</a>
                  <button class="btn btn-danger btn-sm" data-delete="${escapeHtml(t.transaction_id)}">Delete</button>
                </td>
              </tr>`
            )
            .join("")
        : `<tr><td colspan="7" class="muted">No matching transactions found.</td></tr>`;

      body.querySelectorAll("[data-delete]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = btn.getAttribute("data-delete");
          await apiFetch(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
          loadHistory();
        });
      });
    } catch (err) {
      body.innerHTML = `<tr><td colspan="7" class="muted">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  document.querySelectorAll("#historyQuickChips .chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#historyQuickChips .chip-btn").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      document.getElementById("riskFilter").value = chip.getAttribute("data-risk");
      page = 1;
      loadHistory();
    });
  });

  document.getElementById("applyFilterBtn").addEventListener("click", () => {
    page = 1;
    loadHistory();
  });

  document.getElementById("prevPageBtn").addEventListener("click", () => {
    if (page > 1) {
      page -= 1;
      loadHistory();
    }
  });

  document.getElementById("nextPageBtn").addEventListener("click", () => {
    if (page < totalPages) {
      page += 1;
      loadHistory();
    }
  });

  document.getElementById("exportCsvBtn").addEventListener("click", () => {
    window.location.href = `/api/history/export?${buildParams(false)}`;
  });

  loadHistory();
});
