/* Câu 1: mô phỏng chuyển động Brown chạy trực tiếp và phân tích số liệu.
 *
 * Máy chủ (NumPy) tạo quỹ đạo và các số liệu thống kê theo từng bước
 * qua /api/brownian. Trình duyệt vẽ hình 3D, bảng số liệu và hai biểu đồ.
 */
(() => {
  const canvas = document.getElementById("sim");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  const el = {
    particles: document.getElementById("sim-particles"),
    steps: document.getElementById("sim-steps"),
    speed: document.getElementById("sim-speed"),
    toggle: document.getElementById("sim-toggle"),
    fresh: document.getElementById("sim-new"),
    outParticles: document.getElementById("out-particles"),
    outSteps: document.getElementById("out-steps"),
    outSpeed: document.getElementById("out-speed"),
    readStep: document.getElementById("readout-step"),
    readInside: document.getElementById("readout-inside"),
    readDist: document.getElementById("readout-dist"),
    statsBody: document.querySelector("#stats-table tbody"),
    distMean: document.getElementById("stat-dist-mean"),
    distMedian: document.getElementById("stat-dist-median"),
    histCanvas: document.getElementById("chart-hist"),
    timeCanvas: document.getElementById("chart-dist-time"),
    legend: document.getElementById("coord-legend"),
  };

  // Ba hình chiếu: (trục ngang, trục đứng) theo chỉ số 0 = x, 1 = y, 2 = z
  const PROJ = [
    { canvas: document.getElementById("proj-xy"), a: 0, b: 1, name: "xy" },
    { canvas: document.getElementById("proj-yz"), a: 1, b: 2, name: "yz" },
    { canvas: document.getElementById("proj-xz"), a: 0, b: 2, name: "xz" },
  ].filter((p) => p.canvas);

  const PALETTE = ["#FF5FA2", "#8B5CF6", "#D946EF", "#7C5CFF", "#FF8AC4",
                   "#A855F7", "#F472B6", "#6D28D9", "#EC4899", "#C084FC"];
  const TRAIL = 60;
  const SIM_FPS = 20;        // 20 bước mỗi giây: tốc độ mặc định, khớp với video
  const YAW_RATE = 0.12;     // radian mỗi giây
  let runSeed = 8;           // seed 8: đúng lần chạy của video mẫu (null = ngẫu nhiên)
  const CAMERA = 18;          // camera gần hơn: phối cảnh rõ, hộp trông như khối 3D thật
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = (v, d = 2) => Number(v).toLocaleString("vi-VN", {
    minimumFractionDigits: d, maximumFractionDigits: d,
  });

  let data = null;
  let t = 0;
  let playing = !reduceMotion;
  let yaw = 0.6;
  let dragYaw = 0;           // độ xoay do người dùng kéo chuột
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let lastFrame = performance.now();
  let lastIdx = -1;
  let histChart = null;
  let timeChart = null;

  /* ---------- Chiếu 3D lên màn hình ---------- */

  // Độ dịch nhẹ của cả khối, tạo cảm giác lơ lửng
  const float = { x: 0, y: 0 };
  let pitchBase = 0.42;     // góc nhìn từ trên xuống, để thấy mặt trên của hộp
  // người dùng kéo chuột để đổi
  let pitchWobble = 0;

  function project(p, w, h) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const pitchNow = pitchBase + pitchWobble;
    const cp = Math.cos(pitchNow), sp = Math.sin(pitchNow);
    const x1 = p[0] * cy - p[1] * sy;
    const y1 = p[0] * sy + p[1] * cy;
    const y2 = y1 * cp - p[2] * sp;
    const z2 = y1 * sp + p[2] * cp;
    const depth = CAMERA - y2;             // càng lớn càng xa camera
    const k = Math.min(w, h) * 0.5;   // hộp vừa khung ở mọi góc nhìn
    return {
      x: w / 2 + float.x + (x1 * k) / depth,
      y: h / 2 + float.y - (z2 * k) / depth,
      depth,
    };
  }

  // Hộp kín: sáu mặt tường được tô mờ, vẽ từ xa đến gần, sau đó vẽ các cạnh
  function drawBox(w, h, box) {
    const faces = [];
    for (let axis = 0; axis < 3; axis++) {
      for (const s of [-1, 1]) {
        const others = [0, 1, 2].filter((a) => a !== axis);
        const corners = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([u, v]) => {
          const p = [0, 0, 0];
          p[axis] = s * box;
          p[others[0]] = u ? box : -box;
          p[others[1]] = v ? box : -box;
          return project(p, w, h);
        });
        const depth = corners.reduce((a, q) => a + q.depth, 0) / 4;
        faces.push({ corners, depth });
      }
    }
    faces.sort((a, b) => b.depth - a.depth);   // xa nhất vẽ trước
    faces.forEach((f) => {
      ctx.beginPath();
      f.corners.forEach((q, i) => (i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y)));
      ctx.closePath();
      ctx.fillStyle = "rgba(139, 92, 246, 0.09)";
      ctx.fill();
    });

    const c = [-box, box];
    const corners = [];
    for (const x of c) for (const y of c) for (const z of c) corners.push([x, y, z]);
    ctx.strokeStyle = "rgba(200, 190, 255, 0.7)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    for (let i = 0; i < 8; i++) {
      for (let j = i + 1; j < 8; j++) {
        const diff = corners[i].filter((v, k) => v !== corners[j][k]).length;
        if (diff !== 1) continue;
        const a = project(corners[i], w, h);
        const b = project(corners[j], w, h);
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
      }
    }
    ctx.stroke();
  }

  function render() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    ctx.clearRect(0, 0, w, h);
    if (!data) return;

    drawBox(w, h, data.box);

    const idx = Math.min(Math.floor(t), data.steps);
    const start = Math.max(0, idx - TRAIL);
    const pos = data.positions;

    for (let i = 0; i < data.particles; i++) {
      const color = PALETTE[i % PALETTE.length];
      for (let k = start; k < idx; k++) {
        const a = (k - start + 1) / (idx - start + 1);
        const p = project(pos[k][i], w, h);
        const q = project(pos[k + 1][i], w, h);
        ctx.globalAlpha = 0.15 + 0.85 * a;
        ctx.strokeStyle = color;
        ctx.lineWidth = 0.8 + 1.6 * a;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
      }
      const head = project(pos[idx][i], w, h);
      ctx.globalAlpha = 1;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(head.x, head.y, 3.4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  /* ---------- Số liệu và biểu đồ ---------- */

  function distancesAt(idx) {
    const out = [];
    for (let i = 0; i < data.particles; i++) {
      const p = data.positions[idx][i];
      const p0 = data.positions[0][i];
      out.push(Math.hypot(p[0] - p0[0], p[1] - p0[1], p[2] - p0[2]));
    }
    return out;
  }

  function histogram(values, bins = 8) {
    const max = Math.max(...values, 1e-9);
    const counts = new Array(bins).fill(0);
    values.forEach((v) => {
      const b = Math.min(bins - 1, Math.floor((v / max) * bins));
      counts[b] += 1;
    });
    const labels = counts.map((_, b) => `${fmt((max * b) / bins, 1)}–${fmt((max * (b + 1)) / bins, 1)}`);
    return { counts, labels };
  }

  function renderStats(idx) {
    const names = ["x", "y", "z"];
    const mean = data.mean_xyz[idx];
    const median = data.median_xyz[idx];
    const std = data.std_xyz[idx];
    el.statsBody.innerHTML = names.map((n, k) =>
      `<tr><th scope="row">${n}</th><td>${fmt(mean[k], 3)}</td><td>${fmt(median[k], 3)}</td><td>${fmt(std[k], 3)}</td></tr>`
    ).join("");

    el.readInside.textContent = `${data.inside[idx]} / ${data.particles}`;
    el.distMean.textContent = fmt(data.dist_mean[idx], 2);
    el.distMedian.textContent = fmt(data.dist_median[idx], 2);
    el.readDist.textContent = fmt(data.dist_mean[idx], 2);
  }

  function renderCharts(idx) {
    const h = histogram(distancesAt(idx));
    if (!histChart) {
      histChart = new Chart(el.histCanvas, {
        type: "bar",
        data: { labels: h.labels, datasets: [{ label: "Số hạt", data: h.counts,
          backgroundColor: "#8B5CF6", borderColor: "#2B1840", borderWidth: 1.5, borderRadius: 6 }] },
        options: { animation: false, plugins: { legend: { display: false } },
          scales: { x: { title: { display: true, text: "Khoảng cách tới điểm xuất phát" } },
                    y: { title: { display: true, text: "Số hạt" }, beginAtZero: true, ticks: { precision: 0 } } } },
      });
    } else {
      histChart.data.labels = h.labels;
      histChart.data.datasets[0].data = h.counts;
      histChart.update("none");
    }

    const labels = Array.from({ length: idx + 1 }, (_, k) => k);
    const meanSeries = data.dist_mean.slice(0, idx + 1);
    const medSeries = data.dist_median.slice(0, idx + 1);
    if (!timeChart) {
      timeChart = new Chart(el.timeCanvas, {
        type: "line",
        data: { labels, datasets: [
          { label: "Trung bình", data: meanSeries, borderColor: "#8B5CF6", backgroundColor: "#8B5CF6", borderWidth: 2, pointRadius: 0, tension: 0.2 },
          { label: "Trung vị", data: medSeries, borderColor: "#FF5FA2", backgroundColor: "#FF5FA2", borderWidth: 2, pointRadius: 0, tension: 0.2 },
        ] },
        options: { animation: false, interaction: { mode: "index", intersect: false },
          scales: { x: { title: { display: true, text: "Bước thời gian" }, ticks: { maxTicksLimit: 10 } },
                    y: { title: { display: true, text: "Khoảng cách" }, beginAtZero: true } },
          plugins: { legend: { position: "bottom", labels: { usePointStyle: true } } } },
      });
    } else {
      timeChart.data.labels = labels;
      timeChart.data.datasets[0].data = meanSeries;
      timeChart.data.datasets[1].data = medSeries;
      timeChart.update("none");
    }
  }

  // Vẽ một hình chiếu: vệt và vị trí hiện tại của mọi hạt, nền lưới như video mẫu
  function drawProjection(p, idx) {
    const c = p.canvas;
    const g = c.getContext("2d");
    const w = c.clientWidth;
    const h = c.clientHeight;
    g.clearRect(0, 0, w, h);

    const pad = 26;
    const size = Math.min(w, h) - 2 * pad;
    const ox = (w - size) / 2;
    const oy = (h - size) / 2;
    const X = (v) => ox + ((v + data.box) / (2 * data.box)) * size;
    const Y = (v) => oy + ((data.box - v) / (2 * data.box)) * size;

    // lưới chấm và khung
    g.setLineDash([2, 3]);
    g.strokeStyle = "rgba(230, 225, 255, 0.22)";
    g.lineWidth = 1;
    [-data.box / 2, 0, data.box / 2].forEach((v) => {
      g.beginPath(); g.moveTo(X(v), oy); g.lineTo(X(v), oy + size); g.stroke();
      g.beginPath(); g.moveTo(ox, Y(v)); g.lineTo(ox + size, Y(v)); g.stroke();
    });
    g.setLineDash([]);
    g.strokeStyle = "rgba(200, 190, 255, 0.7)";
    g.strokeRect(ox, oy, size, size);

    // nhãn thang đo và tên hình chiếu
    g.fillStyle = "#EDE7FF";
    g.font = "11px Figtree, sans-serif";
    [-data.box, 0, data.box].forEach((v) => {
      g.textAlign = "center";
      g.fillText(String(v), X(v), oy + size + 14);
      g.textAlign = "right";
      g.fillText(String(v), ox - 5, Y(v) + 4);
    });
    g.textAlign = "left";
    g.font = "bold 13px Bricolage Grotesque, sans-serif";
    g.fillText(p.name, ox, oy - 8);

    // vệt đường đi và vị trí hiện tại
    const start = Math.max(0, idx - TRAIL);
    for (let i = 0; i < data.particles; i++) {
      const color = PALETTE[i % PALETTE.length];
      for (let k = start; k < idx; k++) {
        const a = (k - start + 1) / (idx - start + 1);
        const p0 = data.positions[k][i];
        const p1 = data.positions[k + 1][i];
        g.globalAlpha = 0.15 + 0.85 * a;
        g.strokeStyle = color;
        g.lineWidth = 0.8 + 1.2 * a;
        g.beginPath();
        g.moveTo(X(p0[p.a]), Y(p0[p.b]));
        g.lineTo(X(p1[p.a]), Y(p1[p.b]));
        g.stroke();
      }
      const head = data.positions[idx][i];
      g.globalAlpha = 1;
      g.fillStyle = color;
      g.beginPath();
      g.arc(X(head[p.a]), Y(head[p.b]), 2.8, 0, Math.PI * 2);
      g.fill();
    }
    g.globalAlpha = 1;
  }

  function renderProjections(idx) {
    PROJ.forEach((p) => drawProjection(p, idx));
  }

  // Chú thích tọa độ của vài hạt, như video mẫu
  let legendFor = -1;
  function renderLegend(idx) {
    if (!el.legend || !data) return;
    if (legendFor !== data.positions.length * 1000 + data.particles) {
      legendFor = data.positions.length * 1000 + data.particles;
      const n = data.particles;
      const picks = [...new Set([0, Math.floor(n * 0.3), Math.floor(n * 0.6), n - 1])];
      el.legend.innerHTML = "";
      picks.forEach((i) => {
        const span = document.createElement("span");
        span.dataset.index = String(i);
        const dot = document.createElement("i");
        dot.style.background = PALETTE[i % PALETTE.length];
        span.appendChild(dot);
        span.textNode = document.createTextNode("");
        span.appendChild(span.textNode);
        el.legend.appendChild(span);
      });
    }
    [...el.legend.children].forEach((span) => {
      const i = Number(span.dataset.index);
      const p = data.positions[idx][i];
      span.textNode.textContent = `Hạt ${i + 1}: (${p[0].toFixed(2)}, ${p[1].toFixed(2)}, ${p[2].toFixed(2)})`;
    });
  }

  function updateReadouts() {
    if (!data) return;
    const idx = Math.min(Math.floor(t), data.steps);
    el.readStep.textContent = `${idx} / ${data.steps}`;
    if (idx !== lastIdx) {
      lastIdx = idx;
      renderStats(idx);
      renderCharts(idx);
      renderProjections(idx);
      renderLegend(idx);
    }
  }

  /* ---------- Kích thước, vòng lặp, tải dữ liệu ---------- */

  function sizeCanvas(c) {
    const dpr = window.devicePixelRatio || 1;
    c.width = c.clientWidth * dpr;
    c.height = c.clientHeight * dpr;
    c.getContext("2d").setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function resize() {
    sizeCanvas(canvas);
    PROJ.forEach((p) => sizeCanvas(p.canvas));
    lastIdx = -1;   // vẽ lại ngay
  }

  function loop(now) {
    const dt = (now - lastFrame) / 1000;
    lastFrame = now;
    if (playing && data) {
      t += dt * Number(el.speed.value);
      if (t >= data.steps) t = 0;
    }
    // Đồng hồ mô phỏng: 20 bước = 1 giây, nên mọi khung khớp với video mẫu
    const clock = t / SIM_FPS;
    yaw = 0.6 + dragYaw + YAW_RATE * clock;
    float.y = Math.sin(clock * 0.9) * 7;
    float.x = Math.sin(clock * 0.55) * 5;
    pitchWobble = Math.sin(clock * 0.4) * 0.08;
    render();
    updateReadouts();
    requestAnimationFrame(loop);
  }

  async function loadRun() {
    const seedPart = runSeed === null ? "" : `&seed=${runSeed}`;
    const url = `/api/brownian?particles=${el.particles.value}&steps=${el.steps.value}${seedPart}`;
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Lỗi ${res.status}`);
    data = await res.json();
    t = 0;
    lastIdx = -1;
  }

  function showError(err) {
    console.error(err);
    el.readStep.textContent = "Không tải được";
  }

  el.particles.addEventListener("input", () => { el.outParticles.textContent = el.particles.value; });
  el.particles.addEventListener("change", () => loadRun().catch(showError));
  el.steps.addEventListener("input", () => { el.outSteps.textContent = el.steps.value; });
  el.steps.addEventListener("change", () => loadRun().catch(showError));
  el.speed.addEventListener("input", () => { el.outSpeed.textContent = el.speed.value; });

  el.toggle.addEventListener("click", () => {
    playing = !playing;
    el.toggle.textContent = playing ? "Tạm dừng" : "Phát";
  });
  el.fresh.addEventListener("click", () => { runSeed = null; loadRun().catch(showError); });

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    dragYaw += (e.clientX - lastX) * 0.01;
    pitchBase = Math.max(-1.2, Math.min(1.2, pitchBase + (e.clientY - lastY) * 0.005));
    lastX = e.clientX;
    lastY = e.clientY;
  });
  canvas.addEventListener("pointerup", () => { dragging = false; });
  canvas.addEventListener("pointercancel", () => { dragging = false; });
  window.addEventListener("resize", resize);

  if (reduceMotion) el.toggle.textContent = "Phát";
  resize();
  loadRun().catch(showError);
  requestAnimationFrame(loop);
})();
