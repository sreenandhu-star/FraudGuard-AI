/* ===================================================================
   FraudGuard AI — Lightly Dim 3D Floating Fraud-Math Background
   Slowly drifting 3D mathematical formulas, ML equations, and symbols
   used in fraud detection, rendered in subtle Black, White & Yellow.
   =================================================================== */

(function () {
  const canvas = document.getElementById("bg3dCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const prefersReduced =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let width = 0;
  let height = 0;
  let dpr = 1;

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  resize();
  window.addEventListener("resize", resize);

  // Real ML & Fraud Detection Calculations + Math Symbols
  const FORMULAS = [
    "P(Fraud | x) = 1 / (1 + e⁻ᶻ)",
    "z = (x − μ) / σ",
    "h⁽¹⁾ = ReLU(W·x + b)",
    "ŷ = σ(∑ wᵢxᵢ + b)",
    "L = −[y·log(p) + (1−y)·log(1−p)]",
    "Recall = TP / (TP + FN)",
    "Precision = TP / (TP + FP)",
    "F1 = 2·P·R / (P + R)",
    "ROC-AUC = ∫ TPR d(FPR)",
    "|x − μ| / σ ≥ 3.0",
    "x = [Time, V₁…V₂₈, Amount]",
    "P(Fraud) ≥ 0.70 → HIGH",
    "∇θ J(θ) = ∂L / ∂w",
    "σ(z) = 1 / (1 + exp(−z))",
    "Δp = P(x) − P(x̄ᵢ)",
  ];

  const SYMBOLS = [
    "∑", "σ", "μ", "θ", "∇", "λ", "∂", "∫", "√", "≥", "∈", "Δ", "α", "β", "π", "≈", "≠", "×"
  ];

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  const items = [];
  // 22 floating 3D math equations
  for (let i = 0; i < 22; i++) {
    items.push({
      text: FORMULAS[i % FORMULAS.length],
      isSymbol: false,
      x: rand(-740, 740),
      y: rand(-420, 420),
      z: rand(240, 960),
      vx: rand(-0.12, 0.12),
      vy: rand(-0.18, -0.05),
      vz: rand(-0.12, 0.12),
      tilt: rand(-0.14, 0.14),
      dtilt: rand(-0.0008, 0.0008),
      baseSize: rand(14, 18),
      color: i % 2 === 0 ? "250, 204, 21" : "255, 255, 255",
      phase: rand(0, Math.PI * 2),
    });
  }

  // 26 floating 3D mathematical symbols
  for (let i = 0; i < 26; i++) {
    items.push({
      text: SYMBOLS[i % SYMBOLS.length],
      isSymbol: true,
      x: rand(-760, 760),
      y: rand(-430, 430),
      z: rand(220, 980),
      vx: rand(-0.14, 0.14),
      vy: rand(-0.20, -0.06),
      vz: rand(-0.14, 0.14),
      tilt: rand(-0.28, 0.28),
      dtilt: rand(-0.0014, 0.0014),
      baseSize: rand(22, 34),
      color: i % 3 === 0 ? "250, 204, 21" : "255, 255, 255",
      phase: rand(0, Math.PI * 2),
    });
  }

  // Subtle 3D data-point dots for depth
  const dots = [];
  for (let i = 0; i < 32; i++) {
    dots.push({
      x: rand(-740, 740),
      y: rand(-420, 420),
      z: rand(220, 960),
      vx: rand(-0.08, 0.08),
      vy: rand(-0.12, -0.03),
      r: rand(1.1, 2.0),
      yellow: i % 3 === 0,
    });
  }

  function project(x, y, z) {
    const fov = 560;
    const scale = fov / Math.max(z, 100);
    return [width * 0.5 + x * scale, height * 0.5 + y * scale, scale];
  }

  let tick = 0;

  function drawFrame() {
    ctx.clearRect(0, 0, width, height);
    tick += 0.01;

    // 1. Subtle dim 3D coordinate dots
    for (const d of dots) {
      if (!prefersReduced) {
        d.x += d.vx;
        d.y += d.vy;
        if (d.y < -440) d.y = 440;
        if (d.x < -760) d.x = 760;
        if (d.x > 760) d.x = -760;
      }
      const [px, py, sc] = project(d.x, d.y, d.z);
      const alpha = Math.max(0.05, Math.min(0.18, sc * 0.14));
      ctx.beginPath();
      ctx.arc(px, py, d.r * sc, 0, Math.PI * 2);
      ctx.fillStyle = d.yellow
        ? `rgba(250, 204, 21, ${alpha.toFixed(3)})`
        : `rgba(255, 255, 255, ${(alpha * 0.8).toFixed(3)})`;
      ctx.fill();
    }

    // 2. Sort back-to-front by Z depth and render lightly dim 3D math
    items.sort((a, b) => b.z - a.z);

    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    for (const item of items) {
      if (!prefersReduced) {
        item.x += item.vx + Math.sin(tick + item.phase) * 0.07;
        item.y += item.vy;
        item.z += item.vz;
        item.tilt += item.dtilt;

        if (item.y < -450) item.y = 450;
        if (item.x < -760) item.x = 760;
        if (item.x > 760) item.x = -760;
        if (item.z < 220) item.vz = Math.abs(item.vz);
        if (item.z > 980) item.vz = -Math.abs(item.vz);
      }

      const [px, py, sc] = project(item.x, item.y, item.z);
      const depthFactor = Math.max(0.25, Math.min(1, 520 / item.z));
      // Lightly dim opacity so math stays clearly readable in background without glare
      const alpha = +((item.isSymbol ? 0.24 : 0.21) * depthFactor).toFixed(3);
      const fontSize = Math.max(10, Math.round(item.baseSize * sc));

      ctx.save();
      ctx.translate(px, py);
      // 3D perspective skew + gentle tilt
      ctx.transform(1, Math.sin(item.tilt) * 0.12, Math.cos(item.tilt) * 0.06, 1, 0, 0);
      ctx.font = item.isSymbol
        ? `700 ${fontSize}px 'Inter', Georgia, serif`
        : `600 ${fontSize}px 'JetBrains Mono', 'Consolas', monospace`;
      ctx.fillStyle = `rgba(${item.color}, ${alpha})`;
      ctx.fillText(item.text, 0, 0);
      ctx.restore();
    }

    if (!prefersReduced) {
      requestAnimationFrame(drawFrame);
    }
  }

  drawFrame();
})();
