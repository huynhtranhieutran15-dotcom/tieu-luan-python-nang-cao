/* Câu 4: GDP và lạm phát Việt Nam.
 *
 * Năm biểu đồ seaborn được vẽ trên máy chủ. Trang này gắn ảnh vào đúng chỗ,
 * điền bảng số liệu kiểm định và viết phần nhận xét từ cùng một nguồn dữ liệu.
 */
(() => {
  const analysisBox = document.getElementById("analysis-macro");
  if (!analysisBox) return;

  const fmt = (v, digits = 2) =>
    Number(v).toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });

  const setField = (key, text) => {
    document.querySelectorAll(`[data-field="${key}"]`).forEach((node) => { node.textContent = text; });
  };

  function strengthOf(r) {
    const size = Math.abs(r);
    if (size < 0.2) return "gần như không có quan hệ tuyến tính";
    if (size < 0.5) return "có quan hệ yếu";
    if (size < 0.8) return "có quan hệ vừa";
    return "có quan hệ mạnh";
  }

  function significance(p) {
    return p < 0.05 ? "có ý nghĩa thống kê" : "chưa đủ bằng chứng (p ≥ 0,05)";
  }

  function renderTables(d) {
    document.querySelector("#periods-table tbody").innerHTML = d.periods
      .map((p) => `<tr><th scope="row">${p["giai đoạn"]}</th><td>${p["số năm"]}</td>
        <td>${fmt(p["GDP trung bình"])}%</td><td>${fmt(p["lạm phát trung bình"])}%</td>
        <td>${fmt(p["lạm phát cao nhất"])}%</td></tr>`)
      .join("");

    document.querySelector("#lag-table tbody").innerHTML = d.lag
      .map((l) => `<tr><th scope="row">${l["độ trễ (năm)"]}</th><td>${fmt(l.r, 3)}</td>
        <td>${fmt(l.p, 3)}</td><td>${l.n}</td></tr>`)
      .join("");

    document.querySelector("#stats-macro tbody").innerHTML = `
      <tr><th scope="row">Pearson, tất cả các năm</th><td>${fmt(d.pearson_r, 3)}</td><td>${fmt(d.pearson_p, 3)}</td>
        <td>${significance(d.pearson_p)}</td></tr>
      <tr><th scope="row">Spearman (xếp hạng)</th><td>${fmt(d.spearman_rho, 3)}</td><td>${fmt(d.spearman_p, 3)}</td>
        <td>${significance(d.spearman_p)}</td></tr>
      <tr><th scope="row">Pearson, bỏ năm sốc 2008 và 2011</th><td>${fmt(d.calm_r, 3)}</td><td>${fmt(d.calm_p, 3)}</td>
        <td>${significance(d.calm_p)} (n = ${d.calm_n})</td></tr>`;
  }

  function renderAnalysis(d) {
    const byInflation = [...d.rows].sort((a, b) => b.inflation - a.inflation);
    const [top1, top2] = byInflation;
    const byGdp = [...d.rows].sort((a, b) => a.gdp - b.gdp);
    const [low1, low2] = byGdp;
    const lagBest = [...d.lag].sort((a, b) => Math.abs(b.r) - Math.abs(a.r))[0];

    analysisBox.innerHTML = `
      <h3 class="module-title">Nhận xét</h3>
      <p><strong>Mối liên hệ cùng năm.</strong> Hệ số tương quan giữa GDP và lạm phát là r = ${fmt(d.correlation, 3)}
         (p = ${fmt(d.pearson_p, 3)}), nghĩa là hai chỉ số ${strengthOf(d.correlation)} trong giai đoạn ${d.from}–${d.to}.
         Khi bỏ hai năm sốc 2008 và 2011, r chỉ còn ${fmt(d.calm_r, 3)}, vẫn rất yếu.</p>
      <p><strong>Các năm nổi bật.</strong> Lạm phát đạt đỉnh năm ${top1.year} (<strong>${fmt(top1.inflation, 1)}%</strong>)
         và năm ${top2.year} (<strong>${fmt(top2.inflation, 1)}%</strong>). Trong hai năm này GDP vẫn ở mức
         ${fmt(top1.gdp, 1)}% và ${fmt(top2.gdp, 1)}%, nên lạm phát tăng mạnh không kéo theo suy giảm tăng trưởng rõ rệt.
         GDP thấp nhất vào các năm ${low1.year} (${fmt(low1.gdp, 1)}%) và ${low2.year} (${fmt(low2.gdp, 1)}%),
         đúng giai đoạn đại dịch COVID-19, trong khi lạm phát vẫn dưới 4%.</p>
      <p><strong>Theo giai đoạn.</strong> Lạm phát trung bình giảm từ ${fmt(d.avg_inflation_before_2015)}% trước năm 2015
         xuống ${fmt(d.avg_inflation_from_2015)}% từ năm 2015. Trong khi đó GDP không giảm theo chiều đó.</p>
      <p><strong>Độ trễ.</strong> Mối quan hệ mạnh nhất giữa GDP năm t và lạm phát năm t + k là ở k = ${lagBest["độ trễ (năm)"]}
         (r = ${fmt(lagBest.r, 3)}, p = ${fmt(lagBest.p, 3)}). Tất cả các độ trễ đều ${significance(lagBest.p)}.</p>
      <p><strong>Kết luận.</strong> Dữ liệu không cho thấy đánh đổi kiểu đường cong Phillips rõ ràng giữa tăng trưởng và lạm phát.
         Các đỉnh lạm phát có thể đến từ giá năng lượng, lương thực hoặc chính sách tiền tệ, nhưng bộ dữ liệu này không có
         các biến đó nên không kiểm chứng được. Với ${d.n} quan sát và chỉ hai biến, đây là mô tả, không phải bằng chứng nhân quả.</p>`;
  }

  /* ---------- Khởi tạo ---------- */

  const images = {
    "img-macro-timeline": "/api/charts/macro-timeline",
    "img-macro-scatter": "/api/charts/macro-scatter",
    "img-macro-box": "/api/charts/macro-box",
    "img-macro-periods": "/api/charts/macro-periods",
    "img-macro-lag": "/api/charts/macro-lag",
  };
  Object.entries(images).forEach(([id, src]) => {
    const node = document.getElementById(id);
    if (node) node.src = src;
  });

  fetch("/api/macro/summary")
    .then((res) => {
      if (!res.ok) throw new Error(`Lỗi ${res.status}`);
      return res.json();
    })
    .then((d) => {
      setField("from", d.from);
      setField("to", d.to);
      setField("correlation", fmt(d.correlation, 3));
      setField("peak", `${fmt(d.peak_inflation.value, 1)}% (${d.peak_inflation.year})`);
      setField("avg-before", `${fmt(d.avg_inflation_before_2015)}%`);
      setField("avg-after", `${fmt(d.avg_inflation_from_2015)}%`);
      renderTables(d);
      renderAnalysis(d);
    })
    .catch((err) => {
      analysisBox.innerHTML = `<p class="alert">Không tải được phân tích: ${err.message}</p>`;
    });
})();
