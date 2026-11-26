/* Câu 3: hồi quy tuyến tính và hai widget tính toán trực tiếp.
 *
 * Mô hình được huấn luyện trên máy chủ bằng scikit-learn.
 * Mỗi widget tính lại ngay khi người dùng gõ số, không cần bấm nút.
 */
(() => {
  const casesBody = document.querySelector("#cases-table tbody");
  const analysisBox = document.getElementById("analysis-chol");
  if (!casesBody) return;

  const FEATURE_NAME = { age: "tuổi", bmi: "BMI" };
  const fmt = (v, digits = 2) =>
    Number(v).toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });

  async function getJSON(url) {
    const res = await fetch(url);
    const body = await res.json();
    if (!res.ok) throw new Error(body.detail || "Giá trị nhập chưa hợp lệ.");
    return body;
  }

  /* ---------- Bảng ba trường hợp và nhận xét ---------- */

  function renderCases(cases) {
    casesBody.innerHTML = Object.entries(cases)
      .map(([name, c]) => {
        const slopes = Object.entries(c["Hệ số góc"])
          .map(([f, v]) => `${FEATURE_NAME[f]} ${fmt(v, 3)}`)
          .join("; ");
        return `<tr>
          <th scope="row">${name}</th>
          <td>${slopes}</td>
          <td>${fmt(c["Hệ số chặn"], 3)}</td>
          <td>${fmt(c["R²"], 3)}</td>
          <td>${fmt(c["RMSE"], 3)}</td>
        </tr>`;
      })
      .join("");
  }

  function renderAnalysis(data) {
    const m = data.correlation.matrix;   // thứ tự: tuổi, BMI, cholesterol
    const rAgeBmi = m[0][1];
    const rAgeChol = m[0][2];
    const rBmiChol = m[1][2];
    const [c1, c2, c3] = Object.values(data.cases);
    const bmiWithin = c3["R²"] - c1["R²"];

    analysisBox.innerHTML = `
      <h3 class="module-title">Nhận xét</h3>
      <p>Tuổi có tương quan mạnh nhất với cholesterol, r = <strong>${fmt(rAgeChol, 3)}</strong>.
         BMI có tương quan vừa với cholesterol, r = <strong>${fmt(rBmiChol, 3)}</strong>.</p>
      <p>Mô hình chỉ dùng tuổi giải thích được <strong>${fmt(c1["R²"] * 100, 1)}%</strong> biến thiên của cholesterol.
         Mô hình chỉ dùng BMI đạt R² = ${fmt(c2["R²"], 3)}.
         Khi thêm BMI vào mô hình tuổi (trường hợp 3), R² tăng thêm ${fmt(bmiWithin * 100, 1)} điểm phần trăm.
         Lý do là tuổi và BMI cũng tương quan với nhau (r = ${fmt(rAgeBmi, 3)}), nên phần thông tin mà BMI bổ sung đã nằm sẵn trong tuổi.</p>
      <p>Chỉ có ${data.n} người trong dữ liệu, nên các hệ số chỉ mang tính gợi ý. Không nên xem đây là bằng chứng cho quan hệ nhân quả.</p>`;
  }

  /* ---------- Widget 1: tính BMI ---------- */

  const bmiH = document.getElementById("bmi-height");
  const bmiW = document.getElementById("bmi-weight");
  const bmiResult = document.getElementById("bmi-result");
  const bmiMarker = document.getElementById("bmi-marker");

  const CATEGORY_COLOR = ["#8B5CF6", "#22C55E", "#F59E0B", "#FF5FA2", "#E11D48", "#9F1239"];

  function setMarker(bmi) {
    // thang đo từ 15 đến 40
    const pos = Math.max(0, Math.min(1, (bmi - 15) / 25));
    bmiMarker.style.left = `${pos * 100}%`;
  }

  async function updateBmi() {
    try {
      const d = await getJSON(`/api/cholesterol/bmi?${new URLSearchParams({
        height_cm: bmiH.value, weight_kg: bmiW.value })}`);
      bmiResult.innerHTML = `BMI = <strong>${fmt(d.bmi, 1)}</strong> kg/m²
        <small>${d["nhóm"]} · nguy cơ sức khỏe: ${d["nguy cơ"].toLowerCase()}</small>`;
      setMarker(d.bmi);
    } catch (err) {
      bmiResult.innerHTML = `<span class="alert">${err.message}</span>`;
    }
  }

  /* ---------- Widget 2: dự đoán cholesterol ---------- */

  const predH = document.getElementById("pred-height");
  const predW = document.getElementById("pred-weight");
  const predA = document.getElementById("pred-age");
  const predResult = document.getElementById("predict-result");
  const predBody = document.querySelector("#pred-table tbody");
  const scatterCanvas = document.getElementById("chart-pred-scatter");
  let scatter = null;
  let people = null;

  function drawScatter(age, predicted) {
    if (!people) return;   // dữ liệu nền chưa tải xong
    const train = people.age.map((a, i) => ({ x: a, y: people.chol[i] }));
    const you = [{ x: age, y: predicted }];
    if (!scatter) {
      scatter = new Chart(scatterCanvas, {
        type: "scatter",
        data: { datasets: [
          { label: "18 người trong dữ liệu", data: train, backgroundColor: "#8B5CF6", pointRadius: 5 },
          { label: "Người bạn nhập", data: you, backgroundColor: "#FF5FA2", borderColor: "#2B1840",
            borderWidth: 2, pointRadius: 9, pointStyle: "rectRot" },
        ] },
        options: { animation: false,
          scales: { x: { title: { display: true, text: "Tuổi" } },
                    y: { title: { display: true, text: "Cholesterol (mmol/L)" } } },
          plugins: { legend: { position: "bottom", labels: { usePointStyle: true } } } },
      });
    } else {
      scatter.data.datasets[1].data = you;
      scatter.update("none");
    }
  }

  async function updatePrediction() {
    try {
      const d = await getJSON(`/api/cholesterol/predict?${new URLSearchParams({
        height_cm: predH.value, weight_kg: predW.value, age: predA.value })}`);
      predResult.innerHTML = `Cholesterol dự đoán (mô hình 3): <strong>${fmt(d["cholesterol dự đoán"], 2)}</strong> mmol/L
        <small>BMI ${fmt(d.bmi, 1)} · ${d["nhóm"]} · tuổi ${d["tuổi"]}</small>`;
      predBody.innerHTML = Object.entries(d["dự đoán"])
        .map(([name, value]) => `<tr><th scope="row">${name}</th><td>${fmt(value, 2)}</td></tr>`)
        .join("");
      drawScatter(d["tuổi"], d["cholesterol dự đoán"]);
    } catch (err) {
      predResult.innerHTML = `<span class="alert">${err.message}</span>`;
      predBody.innerHTML = "";
    }
  }

  /* ---------- Gắn sự kiện: tính ngay khi gõ ---------- */

  function debounce(fn, ms = 120) {
    let timer = null;
    return () => {
      clearTimeout(timer);
      timer = setTimeout(fn, ms);
    };
  }

  [bmiH, bmiW].forEach((input) => input.addEventListener("input", debounce(updateBmi)));
  [predH, predW, predA].forEach((input) => input.addEventListener("input", debounce(updatePrediction)));

  /* ---------- Khởi tạo ---------- */

  getJSON("/api/cholesterol/analysis")
    .then((data) => {
      renderCases(data.cases);
      renderAnalysis(data);
    })
    .catch((err) => {
      analysisBox.innerHTML = `<p class="alert">Không tải được kết quả hồi quy: ${err.message}</p>`;
    });

  getJSON("/api/cholesterol/dataset")
    .then((d) => {
      people = d;
      updatePrediction();
    })
    .catch(() => {});

  document.getElementById("img-chol-heatmap").src = "/api/charts/chol-heatmap";
  document.getElementById("img-chol-age").src = "/api/charts/chol-age";
  document.getElementById("img-chol-bmi").src = "/api/charts/chol-bmi";

  updateBmi();
})();
