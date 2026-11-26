"""Biểu đồ seaborn cho Câu 3 và Câu 4, trả về ảnh PNG.

Dùng Figure trực tiếp (không dùng pyplot) để an toàn khi FastAPI
xử lý nhiều yêu cầu cùng lúc.
"""

import io

import seaborn as sns
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.services import cholesterol, macro

TEAL = "#8B5CF6"
ORANGE = "#FF5FA2"
INK = "#2B1840"

sns.set_theme(
    style="whitegrid",
    context="notebook",
    font="DejaVu Sans",
    rc={"axes.facecolor": "#FFFAFD", "figure.facecolor": "#FFFFFF",
        "grid.color": "#F0DDEE", "axes.edgecolor": "#2B1840"},
)


def _to_png(fig):
    FigureCanvasAgg(fig)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
    return buf.getvalue()


# ---------- Câu 3 ----------

def cholesterol_scatter(feature):
    """Điểm dữ liệu và đường hồi quy của cholesterol theo tuổi hoặc BMI."""
    df = cholesterol.load_data()
    fig = Figure(figsize=(6.4, 4.4))
    ax = fig.subplots()
    sns.regplot(
        data=df, x=feature, y="chol", ax=ax, color=TEAL,
        scatter_kws={"s": 50, "alpha": 0.85, "edgecolor": "white"},
        line_kws={"color": ORANGE, "lw": 2},
    )
    if feature == "age":
        ax.set(xlabel="Tuổi (năm)", title="Cholesterol theo tuổi")
    else:
        ax.set(xlabel="BMI (kg/m²)", title="Cholesterol theo BMI")
    ax.set_ylabel("Cholesterol (mmol/L)")
    return _to_png(fig)


# ---------- Câu 4 ----------

def macro_timeline():
    """Đường tăng trưởng GDP và lạm phát qua các năm, cùng một trục."""
    d = macro.merged()
    fig = Figure(figsize=(9.5, 4.8))
    ax = fig.subplots()
    sns.lineplot(data=d, x="year", y="gdp", ax=ax, color=TEAL, marker="o", lw=2,
                 label="Tăng trưởng GDP (%)")
    sns.lineplot(data=d, x="year", y="inflation", ax=ax, color=ORANGE, marker="o", lw=2,
                 label="Lạm phát (%)")
    ax.axhline(0, color="#7A8790", lw=0.9)

    peak = d.loc[d["inflation"].idxmax()]
    ax.annotate(
        f"Đỉnh lạm phát {peak['inflation']:.1f}% ({int(peak['year'])})",
        xy=(peak["year"], peak["inflation"]),
        xytext=(peak["year"] + 2.5, peak["inflation"] + 0.8),
        arrowprops={"arrowstyle": "->", "color": INK, "lw": 0.9},
        fontsize=9, color=INK,
    )
    ax.set(xlabel="Năm", ylabel="Phần trăm (%)",
           title="Tăng trưởng GDP và lạm phát Việt Nam, 1996–2024")
    ax.set_ylim(-3, 27)
    ax.legend(frameon=False, loc="lower right")
    return _to_png(fig)


def macro_scatter():
    """Quan hệ giữa GDP và lạm phát trong cùng một năm, kèm đường hồi quy."""
    d = macro.merged()
    fig = Figure(figsize=(6.6, 4.8))
    ax = fig.subplots()
    sns.regplot(
        data=d, x="gdp", y="inflation", ax=ax, color=TEAL,
        scatter_kws={"s": 55, "alpha": 0.85, "edgecolor": "white"},
        line_kws={"color": ORANGE, "lw": 2},
    )
    # Ghi năm cho các điểm nổi bật: lạm phát cao hoặc GDP thấp.
    outliers = d[(d["inflation"] >= 15) | (d["gdp"] <= 3)]
    for _, row in outliers.iterrows():
        ax.annotate(str(int(row["year"])), (row["gdp"], row["inflation"]),
                    xytext=(6, 4), textcoords="offset points", fontsize=9, color=INK)
    ax.set(xlabel="Tăng trưởng GDP (%)", ylabel="Lạm phát (%)",
           title="GDP và lạm phát cùng năm (1996–2024)")
    return _to_png(fig)



def cholesterol_heatmap():
    """Ma trận tương quan giữa tuổi, BMI và cholesterol, vẽ bằng heatmap seaborn."""
    df = cholesterol.load_data()
    corr = df[["age", "bmi", "chol"]].corr()
    fig = Figure(figsize=(5.4, 4.5))
    ax = fig.subplots()
    sns.heatmap(
        corr, annot=True, fmt=".2f", vmin=-1, vmax=1, square=True,
        cmap=sns.light_palette("#8B5CF6", as_cmap=True), linewidths=2, linecolor="#FFFFFF",
        xticklabels=["Tuổi", "BMI", "Cholesterol"], yticklabels=["Tuổi", "BMI", "Cholesterol"],
        cbar_kws={"label": "hệ số r"}, ax=ax,
    )
    ax.set_title("Ma trận tương quan Pearson")
    return _to_png(fig)


def macro_periods():
    """GDP và lạm phát trung bình theo bốn giai đoạn."""
    rows = macro.period_table()
    import pandas as pd
    df = pd.DataFrame(rows)
    long = df.melt(id_vars="giai đoạn", value_vars=["GDP trung bình", "lạm phát trung bình"],
                   var_name="Chỉ số", value_name="Phần trăm (%)")
    fig = Figure(figsize=(8.6, 4.6))
    ax = fig.subplots()
    sns.barplot(data=long, x="giai đoạn", y="Phần trăm (%)", hue="Chỉ số",
                palette=[TEAL, ORANGE], ax=ax)
    ax.set(xlabel="Giai đoạn", title="Trung bình GDP và lạm phát theo giai đoạn")
    ax.legend(frameon=False)
    return _to_png(fig)


def macro_lag():
    """Tương quan giữa GDP năm t và lạm phát năm t + k."""
    import pandas as pd
    df = pd.DataFrame(macro.lag_table())
    fig = Figure(figsize=(7.2, 4.4))
    ax = fig.subplots()
    sns.barplot(data=df, x="độ trễ (năm)", y="r", color=TEAL, ax=ax)
    ax.axhline(0, color=INK, lw=0.9)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.2f", fontsize=9, color=INK)
    ax.set(ylim=(-0.2, 0.4), title="Tương quan theo độ trễ: GDP năm t và lạm phát năm t + k",
           xlabel="Độ trễ k (năm)", ylabel="Hệ số r")
    return _to_png(fig)


def macro_box():
    """Phân bố lạm phát theo giai đoạn: trung vị, khoảng tứ phân vị và các điểm ngoại lai."""
    d = macro.merged()
    d["giai đoạn"] = ""
    for start, end, label in macro.PERIODS:
        d.loc[(d["year"] >= start) & (d["year"] <= end), "giai đoạn"] = label
    fig = Figure(figsize=(7.2, 4.6))
    ax = fig.subplots()
    sns.boxplot(data=d, x="giai đoạn", y="inflation", color="#E9DDFF", ax=ax, fliersize=4)
    sns.stripplot(data=d, x="giai đoạn", y="inflation", color=ORANGE, size=5, ax=ax)
    ax.set(xlabel="Giai đoạn", ylabel="Lạm phát (%)", title="Phân bố lạm phát theo giai đoạn")
    return _to_png(fig)


CHARTS = {
    "chol-age": lambda: cholesterol_scatter("age"),
    "chol-bmi": lambda: cholesterol_scatter("bmi"),
    "chol-heatmap": cholesterol_heatmap,
    "macro-timeline": macro_timeline,
    "macro-scatter": macro_scatter,
    "macro-periods": macro_periods,
    "macro-lag": macro_lag,
    "macro-box": macro_box,
}
