function togglePw() {
  const pw = document.getElementById("password");
  if (pw) {
    pw.type = pw.type === "password" ? "text" : "password";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const alertBox = document.getElementById("authAlert");
  const showAlert = (msg, isSuccess = false) => {
    alertBox.textContent = msg;
    alertBox.className = "alert " + (isSuccess ? "alert-success" : "alert-error");
  };

  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await apiFetch("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
          }),
        });
        window.location.href = "/dashboard";
      } catch (err) {
        showAlert(err.message);
      }
    });
  }

  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    const pwInput = document.getElementById("password");
    const strengthEl = document.getElementById("strength");
    if (pwInput && strengthEl) {
      pwInput.addEventListener("input", () => {
        const v = pwInput.value;
        if (!v) {
          strengthEl.textContent = "";
          return;
        }
        const score = [/[A-Z]/, /[a-z]/, /\d/, /[^A-Za-z0-9]/].filter((r) => r.test(v)).length;
        if (v.length < 8) {
          strengthEl.textContent = "Strength: Weak (min 8 characters)";
          strengthEl.style.color = "var(--danger)";
        } else if (score >= 3) {
          strengthEl.textContent = "Strength: Strong";
          strengthEl.style.color = "var(--success)";
        } else {
          strengthEl.textContent = "Strength: Medium";
          strengthEl.style.color = "var(--warning)";
        }
      });
    }

    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await apiFetch("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({
            full_name: document.getElementById("full_name").value.trim(),
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
            confirm_password: document.getElementById("confirm_password").value,
          }),
        });
        showAlert("Account created! Redirecting to login...", true);
        setTimeout(() => (window.location.href = "/login"), 900);
      } catch (err) {
        showAlert(err.message);
      }
    });
  }
});
