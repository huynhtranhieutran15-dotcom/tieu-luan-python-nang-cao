# Tiểu luận Lập trình Python nâng cao

Một trang web chứa cả bốn câu của tiểu luận, chạy bằng FastAPI và uvicorn.
Góc dưới bên phải có **Thỏ tư vấn**, trợ lý trò chuyện giải đáp thắc mắc.

| Câu | Nội dung | Thư viện chính | Nơi xử lý |
|---|---|---|---|
| 1 | Chuyển động Brown của hạt bụi trong hộp kín | NumPy, matplotlib | `app/services/brownian.py`, `static/js/brownian.js`, `scripts/render_brownian_video.py` |
| 2 | Bảng điều khiển biến động giá cổ phiếu | pandas, Chart.js | `app/services/stocks.py`, `static/js/stocks.js` |
| 3 | Hồi quy tuyến tính cholesterol | scikit-learn | `app/services/cholesterol.py`, `static/js/cholesterol.js` |
| 4 | GDP và lạm phát Việt Nam | pandas, seaborn, scipy | `app/services/macro.py`, `app/services/charts.py`, `static/js/macro.js` |

## Cấu trúc thư mục

```
tieu-luan-python-nang-cao/
├── app/
│   ├── main.py                    # FastAPI: trang chủ, các API, Thỏ tư vấn
│   ├── services/                  # Logic tính toán, tách khỏi giao diện
│   │   ├── brownian.py            # Câu 1: mô phỏng và thống kê hạt bụi
│   │   ├── stocks.py              # Câu 2: đọc abc-8.csv, thống kê, CSV
│   │   ├── cholesterol.py         # Câu 3: hồi quy và dự đoán
│   │   ├── macro.py               # Câu 4: GDP, lạm phát, kiểm định
│   │   ├── charts.py              # Biểu đồ seaborn (PNG)
│   │   └── assistant.py           # Thỏ tư vấn: Claude hoặc Ollama
│   ├── templates/
│   │   ├── base.html              # Khung chung: thanh điều hướng, Thỏ, chân trang
│   │   ├── home.html              # Trang chủ (mục lục)
│   │   └── cau1.html … cau4.html  # Mỗi câu một trang
│   └── static/
│       ├── css/style.css
│       ├── js/                    # main, brownian, stocks, cholesterol, macro, assistant
│       └── video/
│           └── brownian_demo.mp4  # Video mô phỏng 6 phút
├── data/                          # abc-8.csv, health.csv, GDP, lạm phát
├── notebooks/
│   └── tieu_luan_ipywidgets.ipynb # Bản nộp có IpyWidgets cho câu 2 và 3
├── scripts/
│   ├── render_brownian_video.py   # Render video 6 phút (từng bước, chạy tiếp được)
│   └── make_brownian_video.py     # Hàm vẽ khung hình dùng chung
├── tests/
│   ├── test_core.py               # Kiểm thử tính toán
│   └── test_assistant.py          # Kiểm thử Thỏ tư vấn
├── requirements.txt               # Thư viện cho web
├── requirements-notebook.txt      # Thêm ipywidgets cho notebook
├── render.yaml                    # Cấu hình triển khai Render
└── .gitignore
```

## 1. Cài Python

Cần Python 3.10 trở lên. Kiểm tra bằng lệnh:

```powershell
python --version
```

Nếu chưa có, tải từ python.org và khi cài nhớ tick **Add Python to PATH**.

## 2. Tạo môi trường ảo (venv)

Đứng trong thư mục dự án, `tieu-luan-python-nang-cao`.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Nếu PowerShell báo lỗi không cho chạy script, chạy một lần lệnh này rồi thử lại:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**macOS hoặc Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Khi bật thành công, đầu dòng lệnh có chữ `(.venv)`.

## 3. Cài thư viện

Vẫn trong môi trường ảo:

```bash
python -m pip install -r requirements.txt
```

## 4. Chạy trang web bằng uvicorn

```bash
python -m uvicorn app.main:app
```

Khi thấy dòng `Uvicorn running on http://127.0.0.1:8000`, mở trình duyệt và gõ địa chỉ đó.

| Địa chỉ | Nội dung |
|---|---|
| `/` | Trang chủ (mục lục) |
| `/cau-1` | Câu 1: chuyển động Brown |
| `/cau-2` | Câu 2: bảng điều khiển cổ phiếu |
| `/cau-3` | Câu 3: hồi quy cholesterol và widget |
| `/cau-4` | Câu 4: GDP và lạm phát |

- Trang chủ là mục lục. Bấm vào từng câu để mở trang riêng.
- Để dừng máy chủ, bấm Ctrl+C.
- Không dùng `--reload` trên Windows vì có thể lỗi thư mục `.venv`.
- Luôn chạy lệnh từ thư mục gốc dự án (thư mục có `app` và `requirements.txt`).

## 5. Render video mô phỏng (6 phút)

Video trong dự án được vẽ bằng đúng công thức và màu sắc của phần mô phỏng trên trang web, nên hai bên trông giống nhau: cùng nền tối, cùng lớp bụi trôi, cùng bảng màu hồng tím, cùng độ mờ và độ dày của vệt, cùng khối 3D với phối cảnh và ba hình chiếu.

Thông số: 360 giây (6 phút), 20 khung mỗi giây, khung 1280 × 604. Mỗi khung là đúng một bước mô phỏng, nên video chạy bằng tốc độ mặc định của trang web và mượt trên hầu hết máy.

**Bước 5.1. Cài ffmpeg** (phần mềm ghép ảnh thành video):

- Windows: mở PowerShell và chạy `winget install Gyan.FFmpeg`, rồi đóng và mở lại PowerShell.
- macOS: `brew install ffmpeg`
- Linux (Ubuntu): `sudo apt install ffmpeg`

Kiểm tra: `ffmpeg -version` phải hiện số phiên bản.

**Bước 5.2. Bật môi trường ảo và cài thư viện** (nếu chưa làm ở mục 2 và 3).

**Bước 5.3. Chạy lệnh render**, đứng trong thư mục gốc dự án:

```bash
python scripts/render_brownian_video.py
```

Lệnh này làm hai việc:
1. Vẽ 7200 khung hình thành ảnh PNG trong thư mục `build/frames`, theo từng đợt 600 khung. Trên laptop thông thường mất khoảng 20 đến 25 phút. Màn hình sẽ hiện dòng "Đang vẽ khung ...".
2. Ghép ảnh thành `app/static/video/brownian_demo.mp4`.

Có thể đổi độ dài trong khoảng 5 đến 15 phút, ví dụ `python scripts/render_brownian_video.py --seconds 480` cho 8 phút. Video dài hơn 15 phút sẽ làm máy yếu bị giật khi phát, nên script không cho chạy quá giới hạn này.

**Bước 5.4. Nếu bị dừng giữa chừng**, chạy lại đúng lệnh trên. Các đợt đã vẽ sẽ được bỏ qua. Nếu máy yếu và bị treo, thêm `--chunk 200` để giảm lượng ảnh mỗi đợt.

**Bước 5.5. Kiểm tra độ dài:**

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 app/static/video/brownian_demo.mp4
```

Kết quả phải là `360.000000`. Tệp thường khoảng 40 đến 60 MB.

Muốn render chạy nền để không phải đợi trong terminal, trên macOS hoặc Linux dùng `nohup python scripts/render_brownian_video.py > render.log 2>&1 &`. Trên Windows, mở cửa sổ PowerShell riêng và chạy lệnh render ở đó, đừng đóng cửa sổ.

## 6. Bật Thỏ tư vấn

Thỏ trò chuyện được mà **không cần khóa API**. Có ba cách, Thỏ tự chọn cách có sẵn:

**Cách A: không cần làm gì (mặc định).** Nếu máy chủ chưa có khóa, Thỏ tự chạy mô hình ngay trong trình duyệt bằng WebLLM. Yêu cầu:
- Trình duyệt Chrome hoặc Edge bản mới, có WebGPU.
- Lần đầu mở, Thỏ tải mô hình khoảng 1 GB. Các lần sau dùng lại từ bộ nhớ đệm của trình duyệt.

**Cách B: dùng Claude (cần khóa).** Đặt khóa trên máy chủ rồi chạy uvicorn:

   Windows (PowerShell):
   ```powershell
   $env:ANTHROPIC_API_KEY = "sk-ant-..."
   $env:ASSISTANT_PROVIDER = "anthropic"
   python -m uvicorn app.main:app
   ```

   macOS hoặc Linux:
   ```bash
   export ANTHROPIC_API_KEY="sk-ant-..."
   export ASSISTANT_PROVIDER="anthropic"
   python -m uvicorn app.main:app
   ```

**Cách C: dùng Ollama chạy trên máy (không cần khóa, mô hình trên máy bạn).**

1. Tải và cài Ollama từ ollama.com, rồi mở terminal và chạy `ollama pull llama3.2`.
2. Chạy uvicorn với `ASSISTANT_PROVIDER=ollama` (lệnh giống cách B, chỉ đổi giá trị).

Trên Render (mục 8) dùng cách B. Cách A cũng chạy được trên Render vì mô hình chạy trong trình duyệt của người xem.

Mô hình trên trình duyệt có thể trả lời kém chính xác hơn Claude. Nếu cần câu trả lời chất lượng cao, dùng cách B.

## 7. Đưa lên GitHub

**Bước 7.1. Tạo repo trên GitHub:** vào github.com, bấm **New**, đặt tên `tieu-luan-python-nang-cao`, chọn Public hoặc Private, và **không** tick thêm README hay .gitignore.

**Bước 7.2. Cài Git** nếu chưa có (git-scm.com). Video khoảng 58 MB, GitHub khuyên dùng Git LFS cho tệp lớn. Lệnh dưới đây làm việc đó:

```bash
git lfs install
git lfs track "*.mp4"
```

**Bước 7.3. Đưa mã lên** (đứng trong thư mục dự án):

```bash
git init
git add .
git commit -m "Tiểu luận Python nâng cao"
git branch -M main
git remote add origin https://github.com/<tên-bạn>/tieu-luan-python-nang-cao.git
git push -u origin main
```

Lần đầu Git sẽ hỏi tên và email. Dùng `git config --global user.name "Tên bạn"` và `git config --global user.email "email@..."` rồi chạy lại.

Không bao giờ đưa khóa API lên GitHub. Mã nguồn đã đọc khóa từ biến môi trường nên không có khóa trong code.

## 8. Triển khai lên Render

1. Đăng nhập render.com, bấm **New → Blueprint**.
2. Kết nối GitHub và chọn repo `tieu-luan-python-nang-cao`. Render đọc `render.yaml`.
3. Khi Render hỏi `ANTHROPIC_API_KEY`, dán khóa vào. Khóa được lưu bí mật trong Render, không hiện trong code.
4. Bấm **Apply**. Lần build đầu mất vài phút.
5. Khi xong, Render cấp địa chỉ dạng `https://tieu-luan-python-nang-cao.onrender.com`.

Gói miễn phí sẽ tạm ngủ khi không ai dùng, nên lần mở đầu có thể chậm vài chục giây.

## 9. Lỗi thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `ModuleNotFoundError: No module named 'app'` | Chạy lệnh từ thư mục gốc dự án, và dùng `python -m uvicorn app.main:app`. Không chạy trực tiếp file `app/main.py`. |
| `Activate.ps1 cannot be loaded` | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| `Chưa tìm thấy ffmpeg` | Cài ffmpeg theo mục 5.1, rồi mở lại terminal. |
| `address already in use` | Cổng 8000 đang bận. Chạy `python -m uvicorn app.main:app --port 8001`. |
| Video đen hoặc không chạy | Dùng Chrome hoặc Edge. Hoặc tải về bằng nút "Tải video .mp4" và mở bằng VLC. |
| Thỏ báo trình duyệt không có WebGPU | Dùng Chrome hoặc Edge bản mới. Hoặc đặt khóa theo mục 6 cách B. |
| Thỏ báo không kết nối được Ollama | Mở ứng dụng Ollama trên máy, rồi thử lại. |
| Render build lỗi | Kiểm tra `PYTHON_VERSION` trong `render.yaml` và xem log build. |

## Kiểm thử

```bash
python -m pytest -q tests
```

Nếu chưa có pytest: `python -m pip install pytest`.

## Dữ liệu

- `data/abc-8.csv`: 7 mã cổ phiếu, 365 phiên, không có tiêu đề. Đây là dữ liệu thật của bài. Nếu thay tệp khác, chép đè lên tệp này cùng cấu trúc.
- `data/health.csv`: 18 người, gồm tuổi, BMI và cholesterol.
- Hai tệp GDP và lạm phát Việt Nam.
