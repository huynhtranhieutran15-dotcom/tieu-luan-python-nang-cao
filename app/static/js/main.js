/* Phần chung của trang: nền hạt bụi ở phần giới thiệu và thanh điều hướng.
 *
 * Nền hạt bụi dùng cùng ý tưởng với câu 1: mỗi hạt đi ngẫu nhiên
 * (cộng thêm một chút lực mỗi khung hình) và bật lại khi chạm mép.
 * Đưa chuột qua phần giới thiệu sẽ đẩy các hạt ra xa.
 */
(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Nền hạt bụi ---------- */

  const hero = document.querySelector(".hero");
  const canvas = document.getElementById("dust");

  if (hero && canvas) {
    const ctx = canvas.getContext("2d");
    const COLORS = ["#FF5FA2", "#8B5CF6", "#D946EF", "#7C5CFF", "#FF9AC9"];
    const pointer = { x: -9999, y: -9999 };
    let parts = [];
    let w = 0;
    let h = 0;

    function spawn() {
      const count = Math.round(Math.min(120, Math.max(30, (w * h) / 11000)));
      parts = Array.from({ length: count }, () => ({
        x: Math.random() * w,
        y: Math.random() * h,
        vx: 0,
        vy: 0,
        r: 1.2 + Math.random() * 3.2,
        color: COLORS[Math.floor(Math.random() * COLORS.length)],
      }));
    }

    function resize() {
      const dpr = window.devicePixelRatio || 1;
      w = canvas.clientWidth;
      h = canvas.clientHeight;
      canvas.width = w * dpr;
      canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      spawn();
      draw();
    }

    function step() {
      for (const p of parts) {
        // Bước ngẫu nhiên: mỗi khung hình thêm một cú đẩy nhỏ, lực cản làm chậm dần
        p.vx = (p.vx + (Math.random() - 0.5) * 0.25) * 0.96;
        p.vy = (p.vy + (Math.random() - 0.5) * 0.25) * 0.96;

        // Chuột đi qua thì đẩy hạt ra xa
        const dx = p.x - pointer.x;
        const dy = p.y - pointer.y;
        const d2 = dx * dx + dy * dy;
        if (d2 < 9000) {
          const force = ((9000 - d2) / 9000) * 0.02;
          p.vx += dx * force;
          p.vy += dy * force;
        }

        p.x += p.vx;
        p.y += p.vy;

        // Phản xạ ở mép, giống thành hộp trong câu 1
        if (p.x < 0) { p.x = 0; p.vx = -p.vx; }
        if (p.x > w) { p.x = w; p.vx = -p.vx; }
        if (p.y < 0) { p.y = 0; p.vy = -p.vy; }
        if (p.y > h) { p.y = h; p.vy = -p.vy; }
      }
    }

    function draw() {
      ctx.clearRect(0, 0, w, h);
      for (const p of parts) {
        ctx.fillStyle = p.color;
        ctx.globalAlpha = 0.16;                 // quầng mờ
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 3, 0, Math.PI * 2);
        ctx.fill();
        ctx.globalAlpha = 0.85;                 // lõi hạt
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    function loop() {
      step();
      draw();
      requestAnimationFrame(loop);
    }

    hero.addEventListener("pointermove", (e) => {
      const r = canvas.getBoundingClientRect();
      pointer.x = e.clientX - r.left;
      pointer.y = e.clientY - r.top;
    });
    hero.addEventListener("pointerleave", () => {
      pointer.x = -9999;
      pointer.y = -9999;
    });

    window.addEventListener("resize", resize);
    resize();
    if (!reduceMotion) requestAnimationFrame(loop);
  }

  /* ---------- Thanh điều hướng: đánh dấu câu đang xem ---------- */

  const links = Array.from(document.querySelectorAll(".nav-link"));
  const linkFor = new Map(links.map((a) => [a.getAttribute("href").slice(1), a]));

  function markActive(id) {
    links.forEach((a) => a.classList.toggle("is-active", a === linkFor.get(id)));
  }

  if ("IntersectionObserver" in window && links.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) markActive(entry.target.id);
        });
      },
      { rootMargin: "-45% 0px -50% 0px" }   // câu nằm giữa màn hình là câu đang xem
    );
    document.querySelectorAll(".chapter").forEach((sec) => observer.observe(sec));
  }
})();
