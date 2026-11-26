"""Ứng dụng FastAPI: một trang web chứa cả 4 câu của tiểu luận.

Chạy:  uvicorn app.main:app
Mở:    http://127.0.0.1:8000
"""

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from typing import Literal

# Cho phép chạy trực tiếp bằng: python app/main.py
# (thêm thư mục gốc của dự án vào đường dẫn tìm module)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import assistant, brownian, cholesterol, macro, stocks
from app.services.charts import CHARTS

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Tiểu luận Lập trình Python nâng cao", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# ---------- Trang chính: bốn câu nằm trên một trang, chuyển bằng tab ----------

@app.get("/", include_in_schema=False)
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {
        "active": 0,
        "assistant_prompt": assistant.build_system_prompt(None),
    })


def _cau_page(request: Request, n: int):
    return templates.TemplateResponse(request, f"cau{n}.html", {
        "active": n,
        "assistant_prompt": assistant.build_system_prompt(f"cau-{n}"),
    })


@app.get("/cau-1", include_in_schema=False)
def page_cau_1(request: Request):
    return _cau_page(request, 1)


@app.get("/cau-2", include_in_schema=False)
def page_cau_2(request: Request):
    return _cau_page(request, 2)


@app.get("/cau-3", include_in_schema=False)
def page_cau_3(request: Request):
    return _cau_page(request, 3)


@app.get("/cau-4", include_in_schema=False)
def page_cau_4(request: Request):
    return _cau_page(request, 4)


# ---------- Câu 1: chuyển động Brown ----------

@app.get("/api/brownian")
def api_brownian(
    particles: int = Query(30, ge=1, le=80),
    steps: int = Query(400, ge=10, le=7200),
    seed: int | None = Query(None),
):
    traj = brownian.simulate(particles, steps, seed=seed)
    stats = brownian.step_statistics(traj)
    return {
        "box": brownian.BOX_HALF,
        "particles": particles,
        "steps": steps,
        "positions": traj.round(3).tolist(),                 # [bước][hạt][x, y, z]
        "mean_xyz": stats["mean_xyz"].round(3).tolist(),     # [bước][x, y, z]
        "median_xyz": stats["median_xyz"].round(3).tolist(),
        "std_xyz": stats["std_xyz"].round(3).tolist(),
        "dist_mean": stats["dist_mean"].round(3).tolist(),
        "dist_median": stats["dist_median"].round(3).tolist(),
        "inside": stats["inside"].tolist(),
    }


# ---------- Câu 2: cổ phiếu ----------

def _stock_call(fn, *args, **kwargs):
    """Bắt lỗi dữ liệu và trả về HTTP 400 kèm thông báo tiếng Việt."""
    try:
        return fn(*args, **kwargs)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.get("/api/stocks/meta")
def api_stocks_meta():
    df = stocks.load_prices()
    return {"tickers": list(df.columns), "days": int(len(df))}


@app.get("/api/stocks/series")
def api_stocks_series(
    ticker: int = Query(1, ge=1),
    start: int = Query(1, ge=1),
    end: int | None = Query(None, ge=1),
    ma: int = Query(20, ge=2, le=120),
):
    df = stocks.load_prices()
    return _stock_call(stocks.series, df, ticker, start, end, ma)


@app.get("/api/stocks/summary")
def api_stocks_summary(
    ticker: int = Query(1, ge=1),
    start: int = Query(1, ge=1),
    end: int | None = Query(None, ge=1),
):
    df = stocks.load_prices()
    return _stock_call(stocks.summary, df, ticker, start, end)


@app.get("/api/stocks/table")
def api_stocks_table(
    ticker: int = Query(1, ge=1),
    start: int = Query(1, ge=1),
    end: int | None = Query(None, ge=1),
):
    df = stocks.load_prices()
    return _stock_call(stocks.table, df, ticker, start, end)


@app.get("/api/stocks/download")
def api_stocks_download(
    ticker: int = Query(1, ge=1),
    start: int = Query(1, ge=1),
    end: int | None = Query(None, ge=1),
):
    df = stocks.load_prices()
    content = _stock_call(stocks.to_csv, df, ticker, start, end)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="abc-8_ma{ticker}.csv"'},
    )


# ---------- Câu 3: cholesterol ----------

@app.get("/api/cholesterol/analysis")
def api_cholesterol_analysis():
    return cholesterol.analysis()


@app.get("/api/cholesterol/bmi")
def api_cholesterol_bmi(
    height_cm: float = Query(..., ge=100, le=250),
    weight_kg: float = Query(..., ge=20, le=250),
):
    return cholesterol.bmi(height_cm, weight_kg)


@app.get("/api/cholesterol/predict")
def api_cholesterol_predict(
    height_cm: float = Query(..., ge=100, le=250),
    weight_kg: float = Query(..., ge=20, le=250),
    age: int = Query(..., ge=1, le=120),
):
    return cholesterol.predict_all(height_cm, weight_kg, age)


@app.get("/api/cholesterol/dataset")
def api_cholesterol_dataset():
    return cholesterol.dataset()


# ---------- Câu 4: GDP và lạm phát ----------

@app.get("/api/macro/summary")
def api_macro_summary():
    return {**macro.summary(), **macro.extended_summary()}


# ---------- Biểu đồ seaborn (PNG) ----------

@app.get("/api/charts/{name}")
def api_chart(name: str):
    if name not in CHARTS:
        raise HTTPException(status_code=404, detail="Không có biểu đồ này.")
    png = CHARTS[name]()
    return Response(content=png, media_type="image/png",
                    headers={"Cache-Control": "public, max-age=3600"})


# ---------- Trợ lý AI ----------

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    section: str | None = Field(default=None, max_length=20)


@app.post("/api/assistant")
def api_assistant(body: ChatRequest):
    if body.messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="Tin nhắn cuối phải là của người dùng.")
    if body.messages[0].role != "user":
        raise HTTPException(status_code=400, detail="Cuộc trò chuyện phải bắt đầu bằng người dùng.")
    try:
        assistant.require_key()
    except assistant.AssistantError as err:
        raise HTTPException(status_code=err.status, detail=str(err))
    history = [{"role": m.role, "content": m.content} for m in body.messages]
    # Trả lời theo từng đoạn chữ, trình duyệt hiện ra dần
    return StreamingResponse(assistant.stream(history, section=body.section),
                             media_type="text/plain; charset=utf-8")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
