"""Câu 2: Phân tích biến động giá cổ phiếu từ tệp abc-8.csv.

Tệp có 7 cột giá, KHÔNG có tiêu đề: mỗi cột là một mã cổ phiếu,
mỗi dòng là một ngày giao dịch (đánh số 1, 2, 3, ...).

Mọi chỉ số trong API dùng số thứ tự 1-based:
    ticker: 1..7   (mã cổ phiếu thứ mấy)
    start, end: 1..số_ngày (khoảng ngày, bao gồm cả hai đầu)
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "abc-8.csv"
TRADING_DAYS = 252  # số ngày giao dịch trong một năm, dùng để đổi sang số năm


def load_prices(path=DATA_FILE):
    """Đọc giá, đặt tên cột 'Mã 1'...'Mã n' và đánh số ngày từ 1."""
    df = pd.read_csv(path, header=None)
    df = df.apply(pd.to_numeric, errors="coerce").dropna(how="all").ffill()
    df.columns = [f"Mã {i + 1}" for i in range(df.shape[1])]
    df.index = pd.RangeIndex(1, len(df) + 1, name="Ngày")
    return df


def _column(df, ticker):
    if not 1 <= ticker <= df.shape[1]:
        raise ValueError(f"Mã cổ phiếu phải nằm trong khoảng 1 đến {df.shape[1]}.")
    return df.columns[ticker - 1]


def _window(df, start, end):
    """Cắt khoảng ngày [start, end] (đánh số từ 1)."""
    end = end or len(df)
    if not 1 <= start <= end <= len(df):
        raise ValueError(f"Khoảng ngày không hợp lệ. Hãy chọn từ 1 đến {len(df)}.")
    return df.iloc[start - 1:end]


def _clean(values):
    """Đổi NaN thành None để JSON hợp lệ."""
    return [None if pd.isna(v) else round(float(v), 4) for v in values]


def series(df, ticker, start=1, end=None, ma=20):
    """Dữ liệu vẽ biểu đồ: giá, đường trung bình động, lợi suất ngày (%)."""
    col = _column(df, ticker)
    s = _window(df, start, end)[col]
    returns = s.pct_change() * 100
    moving_avg = s.rolling(ma, min_periods=1).mean()
    return {
        "ticker": ticker,
        "name": col,
        "days": s.index.tolist(),
        "price": _clean(s.values),
        "ma": _clean(moving_avg.values),
        "returns": _clean(returns.values),
    }


def summary(df, ticker, start=1, end=None):
    """Bảng số liệu tóm tắt trong khoảng đã chọn."""
    col = _column(df, ticker)
    s = _window(df, start, end)[col]
    daily_log = np.log(s).diff().dropna()
    drawdown = s / s.cummax() - 1

    return {
        "Số ngày": int(len(s)),
        "Giá đầu kỳ": round(float(s.iloc[0]), 2),
        "Giá cuối kỳ": round(float(s.iloc[-1]), 2),
        "Giá trung bình": round(float(s.mean()), 2),
        "Giá thấp nhất": round(float(s.min()), 2),
        "Giá cao nhất": round(float(s.max()), 2),
        "Tổng lợi suất (%)": round(float((s.iloc[-1] / s.iloc[0] - 1) * 100), 2),
        "Biến động năm (%)": round(float(daily_log.std() * np.sqrt(TRADING_DAYS) * 100), 2),
        "Sụt giảm lớn nhất (%)": round(float(drawdown.min() * 100), 2),
    }


def table(df, ticker, start=1, end=None, limit=15):
    """Các dòng cuối của khoảng đã chọn, kèm lợi suất ngày."""
    col = _column(df, ticker)
    s = _window(df, start, end)[col]
    returns = (s.pct_change() * 100).round(2)
    rows = pd.DataFrame({"Ngày": s.index, "Giá": s.round(2).values, "Lợi suất (%)": returns.values})
    rows = rows.tail(limit).iloc[::-1]  # mới nhất lên đầu
    return [
        {
            "Ngày": int(r["Ngày"]),
            "Giá": float(r["Giá"]),
            "Lợi suất (%)": None if pd.isna(r["Lợi suất (%)"]) else float(r["Lợi suất (%)"]),
        }
        for _, r in rows.iterrows()
    ]


def to_csv(df, ticker, start=1, end=None):
    """Xuất khoảng đã chọn thành chuỗi CSV để tải về."""
    col = _column(df, ticker)
    s = _window(df, start, end)[col]
    return s.rename("Giá").to_csv(index_label="Ngày")
