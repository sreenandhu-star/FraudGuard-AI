async function apiFetch(url, options = {}) {
  const opts = {
    credentials: "same-origin",
    headers: {},
    ...options,
  };
  if (opts.body && !(opts.body instanceof FormData) && !opts.headers["Content-Type"]) {
    opts.headers["Content-Type"] = "application/json";
  }
  const resp = await fetch(url, opts);
  const contentType = resp.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await resp.json() : null;
  if (!resp.ok) {
    if (resp.status === 401 && !window.location.pathname.startsWith("/login")) {
      window.location.href = "/login";
    }
    throw new Error((data && data.error) || `Request failed (${resp.status})`);
  }
  return data;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function riskBadge(risk) {
  const r = String(risk || "LOW").toUpperCase();
  const cls = r === "HIGH" ? "HIGH" : r === "MEDIUM" ? "MEDIUM" : "LOW";
  return `<span class="badge ${cls}">${escapeHtml(r)}</span>`;
}

function predBadge(pred, riskLevel) {
  const r = String(riskLevel || "").toUpperCase();
  if (r === "HIGH" || (!r && Number(pred) === 1)) {
    return `<span class="badge badge-fraud">Fraudulent</span>`;
  }
  if (r === "MEDIUM") {
    return `<span class="badge badge-medium">Suspicious</span>`;
  }
  return `<span class="badge badge-legit">Legitimate</span>`;
}

function animateNumber(el, target, duration = 750) {
  if (!el) return;
  const end = Number(target) || 0;
  const t0 = performance.now();
  function step(t) {
    const p = Math.min(1, (t - t0) / duration);
    el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3)));
    if (p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

async function logout() {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } finally {
    window.location.href = "/login";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const path = window.location.pathname;
  document.querySelectorAll("#mainNav a").forEach((a) => {
    if (a.getAttribute("href") === path) a.classList.add("active");
  });

  const hero = document.querySelector(".hero");
  if (hero) {
    hero.style.opacity = 0;
    hero.style.transition = "opacity .7s ease";
    requestAnimationFrame(() => {
      hero.style.opacity = 1;
    });
  }
});
