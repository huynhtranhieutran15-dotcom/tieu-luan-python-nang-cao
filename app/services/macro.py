"""Câu 4: Tăng trưởng GDP và lạm phát của Việt Nam.

Hai tệp:
    vietnam_gdp_growth_1985_2024.csv : Nam, Tang_truong_%   (1985-2024)
    vietnam_inflation_1996_2024.csv  : Nam, Lam_phat_%      (1996-2024)

Phân tích chỉ dùng các năm có ở cả hai tệp (1996-2024).
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def merged(data_dir=DATA_DIR):
    gdp = pd.read_csv(data_dir / "vietnam_gdp_growth_1985_2024.csv")
    inf = pd.read_csv(data_dir / "vietnam_inflation_1996_2024.csv")
    gdp = gdp.rename(columns={"Nam": "year", "Tang_truong_%": "gdp"})
    inf = inf.rename(columns={"Nam": "year", "Lam_phat_%": "inflation"})
    return gdp.merge(inf, on="year", how="inner").sort_values("year").reset_index(drop=True)


def summary():
    """Các con số chính để viết phần phân tích."""
    m = merged()
    r = float(m["gdp"].corr(m["inflation"]))
    slope, intercept = np.polyfit(m["gdp"], m["inflation"], 1)

    peak = m.loc[m["inflation"].idxmax()]
    low_gdp = m.loc[m["gdp"].idxmin()]

    # Tách giai đoạn trước và sau năm 2015 để so sánh lạm phát ổn định hơn.
    early = m[m["year"] < 2015]["inflation"].mean()
    late = m[m["year"] >= 2015]["inflation"].mean()

    return {
        "from": int(m["year"].min()),
        "to": int(m["year"].max()),
        "n": int(len(m)),
        "correlation": round(r, 3),
        "r2": round(r * r, 3),
        "slope": round(float(slope), 3),
        "intercept": round(float(intercept), 3),
        "peak_inflation": {"year": int(peak["year"]), "value": float(peak["inflation"])},
        "lowest_gdp": {"year": int(low_gdp["year"]), "value": float(low_gdp["gdp"])},
        "avg_inflation_before_2015": round(float(early), 2),
        "avg_inflation_from_2015": round(float(late), 2),
        "rows": [
            {"year": int(row.year), "gdp": float(row.gdp), "inflation": float(row.inflation)}
            for row in m.itertuples()
        ],
    }


PERIODS = [
    (1996, 2007, "1996–2007"),
    (2008, 2014, "2008–2014"),
    (2015, 2019, "2015–2019"),
    (2020, 2024, "2020–2024"),
]


def period_table(data_dir=DATA_DIR):
    """Trung bình GDP và lạm phát theo bốn giai đoạn."""
    m = merged(data_dir)
    rows = []
    for start, end, label in PERIODS:
        part = m[(m["year"] >= start) & (m["year"] <= end)]
        rows.append({
            "giai đoạn": label,
            "số năm": int(len(part)),
            "GDP trung bình": round(float(part["gdp"].mean()), 2),
            "lạm phát trung bình": round(float(part["inflation"].mean()), 2),
            "lạm phát cao nhất": round(float(part["inflation"].max()), 2),
        })
    return rows


def lag_table(data_dir=DATA_DIR, max_lag=3):
    """Tương quan giữa GDP năm t và lạm phát năm t + k, với k = 0..max_lag."""
    from scipy.stats import pearsonr

    m = merged(data_dir)
    rows = []
    for k in range(max_lag + 1):
        x = m["gdp"].iloc[: len(m) - k].to_numpy()
        y = m["inflation"].iloc[k:].to_numpy()
        r, p = pearsonr(x, y)
        rows.append({"độ trễ (năm)": k, "r": round(float(r), 3), "p": round(float(p), 3), "n": int(len(x))})
    return rows


def extended_summary(data_dir=DATA_DIR):
    """Thêm kiểm định thống kê (Pearson, Spearman) và bỏ các năm sốc để so sánh."""
    from scipy.stats import pearsonr, spearmanr

    m = merged(data_dir)
    r, p = pearsonr(m["gdp"], m["inflation"])
    rho, p_rho = spearmanr(m["gdp"], m["inflation"])
    calm = m[~m["year"].isin([2008, 2011])]
    r_calm, p_calm = pearsonr(calm["gdp"], calm["inflation"])
    return {
        "pearson_r": round(float(r), 3),
        "pearson_p": round(float(p), 3),
        "spearman_rho": round(float(rho), 3),
        "spearman_p": round(float(p_rho), 3),
        "calm_r": round(float(r_calm), 3),
        "calm_p": round(float(p_calm), 3),
        "calm_n": int(len(calm)),
        "periods": period_table(data_dir),
        "lag": lag_table(data_dir),
    }
