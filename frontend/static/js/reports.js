document.addEventListener("DOMContentLoaded", () => {
  const alertBox = document.getElementById("reportAlert");
  const showMsg = (msg, ok = true) => {
    alertBox.textContent = msg;
    alertBox.className = "alert " + (ok ? "alert-success" : "alert-error");
  };

  async function loadReports() {
    const body = document.getElementById("reportsBody");
    try {
      const data = await apiFetch("/api/reports");
      body.innerHTML = data.reports.length
        ? data.reports
            .map(
              (r) => `<tr>
                <td>${escapeHtml(r.filename)}</td>
                <td>${escapeHtml(r.format)}</td>
                <td>${(r.size_bytes / 1024).toFixed(1)} KB</td>
                <td>${escapeHtml(r.created_at.replace("T", " ").slice(0, 19))}</td>
                <td style="display: flex; gap: 0.4rem;">
                  <a class="btn btn-outline btn-sm" href="/api/reports/download/${encodeURIComponent(r.filename)}">Download</a>
                  <button class="btn btn-danger btn-sm" data-del="${escapeHtml(r.filename)}">Delete</button>
                </td>
              </tr>`
            )
            .join("")
        : `<tr><td colspan="5" class="muted">No reports generated yet.</td></tr>`;

      body.querySelectorAll("[data-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const fname = btn.getAttribute("data-del");
          await apiFetch(`/api/reports/${encodeURIComponent(fname)}`, { method: "DELETE" });
          loadReports();
        });
      });
    } catch (err) {
      showMsg(err.message, false);
    }
  }

  document.getElementById("reportForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fmt = document.getElementById("reportFormat").value;
    const daysVal = document.getElementById("reportDays").value;
    try {
      const data = await apiFetch("/api/reports/generate", {
        method: "POST",
        body: JSON.stringify({
          format: fmt,
          days: daysVal ? parseInt(daysVal, 10) : null,
        }),
      });
      showMsg(`Generated ${data.report.filename}`, true);
      loadReports();
    } catch (err) {
      showMsg(err.message, false);
    }
  });

  loadReports();
});

