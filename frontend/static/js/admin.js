document.addEventListener("DOMContentLoaded", () => {
  const alertBox = document.getElementById("adminAlert");
  const showMsg = (msg, ok = true) => {
    alertBox.textContent = msg;
    alertBox.className = "alert " + (ok ? "alert-success" : "alert-error");
  };

  async function loadAdmin() {
    try {
      const [ov, usr, txs] = await Promise.all([
        apiFetch("/api/admin/overview"),
        apiFetch("/api/admin/users"),
        apiFetch("/api/admin/transactions"),
      ]);

      document.getElementById("admUsers").textContent = `${ov.active_users} / ${ov.total_users}`;
      document.getElementById("admTx").textContent = ov.total_transactions;
      document.getElementById("admRate").textContent = `${ov.fraud_rate_pct}%`;
      document.getElementById("admModel").textContent = ov.model_loaded
        ? `${ov.model_meta.model_class} (${ov.model_meta.n_features} features)`
        : "Not Loaded";

      const uBody = document.getElementById("adminUsersBody");
      uBody.innerHTML = usr.users
        .map(
          (u) => `<tr>
            <td>${escapeHtml(u.full_name)}</td>
            <td>${escapeHtml(u.email)}</td>
            <td>${escapeHtml(u.role)}</td>
            <td><span class="badge ${u.status === "active" ? "badge-active" : "badge-disabled"}">${escapeHtml(u.status)}</span></td>
            <td>${u.transaction_count}</td>
            <td>
              <button class="btn btn-outline btn-sm" data-toggle="${u.id}" data-next="${u.status === "active" ? "disabled" : "active"}">
                ${u.status === "active" ? "Disable" : "Activate"}
              </button>
            </td>
          </tr>`
        )
        .join("");

      uBody.querySelectorAll("[data-toggle]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = btn.getAttribute("data-toggle");
          const next = btn.getAttribute("data-next");
          try {
            await apiFetch(`/api/admin/users/${id}/status`, {
              method: "PATCH",
              body: JSON.stringify({ status: next }),
            });
            showMsg("User status updated", true);
            loadAdmin();
          } catch (err) {
            showMsg(err.message, false);
          }
        });
      });

      const txBody = document.getElementById("adminTxBody");
      txBody.innerHTML = txs.transactions.length
        ? txs.transactions
            .map(
              (t) => `<tr>
                <td>${escapeHtml(t.transaction_id)}</td>
                <td>${escapeHtml(t.user_email)}</td>
                <td>$${Number(t.transaction_amount).toFixed(2)}</td>
                <td>${predBadge(t.prediction)}</td>
                <td>${riskBadge(t.risk_level)}</td>
                <td>${escapeHtml(t.created_at.replace("T", " ").slice(0, 19))}</td>
              </tr>`
            )
            .join("")
        : `<tr><td colspan="6" class="muted">No transactions recorded.</td></tr>`;
    } catch (err) {
      showMsg(err.message, false);
    }
  }

  loadAdmin();
});

