/* Câu 2: bảng điều khiển phân tích biến động giá cổ phiếu.
 *
 * Ba phần, đúng yêu cầu của đề:
 *   1. Bộ lọc và nút điều khiển
 *   2. Bảng số liệu (kèm cột giải thích từng chỉ số)
 *   3. Biểu đồ
 * Ngoài ra, một câu tóm tắt khoảng đang xem được viết lại mỗi lần đổi bộ lọc.
 */
(() => {
  const el = {
    ticker: document.getElementById("stock-ticker"),
    start: document.getElementById("range-start"),
    end: document.getElementById("range-end"),
    ma: document.getElementById("ma-window"),
    modeButtons: document.querySelectorAll(".seg-btn"),
    reset: document.getElementById("reset-range"),
    download: document.getElementById("download-csv"),
    status: document.getElementById("stock-status"),
    sentence: document.getElementById("stock-sentence"),
    summaryBody: document.querySelector("#summary-table tbody"),
    recentBody: document.querySelector("#recent-table tbody"),
    chartCanvas: document.getElementById("stock-chart"),
  };
  if (!el.chartCanvas) return;

  const state = { days: 0, mode: "price", chart: null, last: null };

  if (window.Chart) {
    Chart.defaults.font.family = "'Figtree', sans-serif";
    Chart.defaults.color = "#5E4B73";
  }

  const MEANING = {
    "Số ngày": "Số phiên trong khoảng bạn chọn.",
    "Giá đầu kỳ": "Giá ở phiên đầu tiên của khoảng.",
    "Giá cuối kỳ": "Giá ở phiên cuối cùng của khoảng.",
    "Giá trung bình": "Trung bình cộng của mọi giá trong khoảng.",
    "Giá thấp nhất": "Giá thấp nhất đạt được trong khoảng.",
    "Giá cao nhất": "Giá cao nhất đạt được trong khoảng.",
    "Tổng lợi suất (%)": "Phần trăm giá thay đổi từ phiên đầu đến phiên cuối.",
    "Biến động năm (%)": "Mức dao động của giá, quy đổi cho một năm (252 phiên). Càng cao, giá càng bất ổn.",
    "Sụt giảm lớn nhất (%)": "Mức giảm sâu nhất so với một đỉnh trước đó, tính theo phần trăm.",
  };

  const fmt = (v, digits = 2) =>
    v === null || v === undefined
      ? "–"
      : Number(v).toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });

  function setStatus(text, isError = false) {
    el.status.textContent = text;
    el.status.style.color = isError ? "#C2185B" : "";
  }

  function currentParams() {
    return new URLSearchParams({
      ticker: el.ticker.value,
      start: el.start.value,
      end: el.end.value,
      ma: el.ma.value,
    });
  }

  async function getJSON(path, params) {
    const res = await fetch(`${path}?${params}`);
    const body = await res.json();
    if (!res.ok) throw new Error(body.detail || "Có lỗi khi tải dữ liệu.");
    return body;
  }

  /* ---------- Câu tóm tắt tự động ---------- */

  function describeVolatility(v) {
    if (v < 15) return "ổn định";
    if (v < 40) return "dao động vừa";
    return "dao động rất mạnh";
  }

  function renderSentence(sum) {
    const up = sum["Tổng lợi suất (%)"] >= 0;
    const verb = up ? "tăng" : "giảm";
    el.sentence.innerHTML =
      `Đang xem <strong>${el.ticker.options[el.ticker.selectedIndex].text}</strong>, từ phiên ` +
      `<strong>${el.start.value}</strong> đến <strong>${el.end.value}</strong> (${sum["Số ngày"]} phiên). ` +
      `Giá ${verb} từ <strong>${fmt(sum["Giá đầu kỳ"])}</strong> lên <strong>${fmt(sum["Giá cuối kỳ"])}</strong> ` +
      `(${up ? "+" : ""}${fmt(sum["Tổng lợi suất (%)"], 1)}%). ` +
      `Mức biến động là <strong>${describeVolatility(sum["Biến động năm (%)"])}</strong>.`;
  }

  /* ---------- Biểu đồ (module 3) ---------- */

  function drawChart(s) {
    const isPrice = state.mode === "price";
    const datasets = isPrice
      ? [
          { label: "Giá", data: s.price, borderColor: "#8B5CF6", backgroundColor: "#8B5CF6",
            borderWidth: 2.2, pointRadius: 0, tension: 0.2 },
          { label: `Trung bình động ${el.ma.value} phiên`, data: s.ma, borderColor: "#FF5FA2",
            backgroundColor: "#FF5FA2", borderWidth: 2, pointRadius: 0, tension: 0.2 },
        ]
      : [
          { label: "Lợi suất từng phiên (%)", data: s.returns, borderColor: "#8B5CF6",
            backgroundColor: "#8B5CF6", borderWidth: 1.4, pointRadius: 0, tension: 0 },
        ];

    if (state.chart) state.chart.destroy();
    state.chart = new Chart(el.chartCanvas, {
      type: "line",
      data: { labels: s.days, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 250 },
        interaction: { mode: "index", intersect: false },
        scales: {
          x: { title: { display: true, text: "Số thứ tự phiên" }, ticks: { maxTicksLimit: 12 } },
          y: {
            title: { display: true, text: isPrice ? "Giá" : "Phần trăm (%)" },
            grid: { color: "#F0DDEE" },
          },
        },
        plugins: { legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8 } } },
      },
    });
  }

  /* ---------- Bảng số liệu (module 2) ---------- */

  function renderSummary(summary) {
    el.summaryBody.innerHTML = Object.entries(summary)
      .map(([label, value]) => {
        const digits = Number.isInteger(value) ? 0 : 2;
        return `<tr><th scope="row">${label}</th><td>${fmt(value, digits)}</td>` +
               `<td class="meaning">${MEANING[label] || ""}</td></tr>`;
      })
      .join("");
  }

  function renderRecent(rows) {
    el.recentBody.innerHTML = rows
      .map((r) => {
        const ret = r["Lợi suất (%)"];
        const cls = ret === null ? "" : ret >= 0 ? "pos" : "neg";
        return `<tr><td>${r["Ngày"]}</td><td>${fmt(r["Giá"])}</td><td class="${cls}">${fmt(ret)}</td></tr>`;
      })
      .join("");
  }

  /* ---------- Làm mới toàn bộ ---------- */

  async function refresh() {
    const s = Number(el.start.value);
    const e = Number(el.end.value);
    if (!(s >= 1 && s <= e && e <= state.days)) {
      setStatus(`Khoảng phiên phải nằm trong 1 đến ${state.days}, và phiên đầu không được lớn hơn phiên cuối.`, true);
      return;
    }
    try {
      const params = currentParams();
      const [series, summary, recent] = await Promise.all([
        getJSON("/api/stocks/series", params),
        getJSON("/api/stocks/summary", params),
        getJSON("/api/stocks/table", params),
      ]);
      drawChart(series);
      renderSummary(summary);
      renderRecent(recent);
      renderSentence(summary);
      setStatus(`Đã cập nhật: ${series.name}, phiên ${s} đến ${e}.`);
    } catch (err) {
      setStatus(err.message, true);
    }
  }

  /* ---------- Khởi tạo ---------- */

  async function init() {
    const meta = await getJSON("/api/stocks/meta", "");
    state.days = meta.days;
    el.ticker.innerHTML = meta.tickers
      .map((name, i) => `<option value="${i + 1}">${name}</option>`)
      .join("");
    el.start.max = meta.days;
    el.end.max = meta.days;
    el.start.value = 1;
    el.end.value = meta.days;
    await refresh();
  }

  el.ticker.addEventListener("change", refresh);
  el.ma.addEventListener("change", refresh);
  el.start.addEventListener("change", refresh);
  el.end.addEventListener("change", refresh);

  el.modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.mode = btn.dataset.mode;
      el.modeButtons.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      refresh();
    });
  });

  el.reset.addEventListener("click", () => {
    el.start.value = 1;
    el.end.value = state.days;
    refresh();
  });

  el.download.addEventListener("click", () => {
    window.location.href = `/api/stocks/download?${currentParams()}`;
  });

  init().catch((err) => setStatus(`Không tải được dữ liệu cổ phiếu: ${err.message}`, true));
})();
