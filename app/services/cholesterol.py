"""Câu 3: Mô hình hồi quy tuyến tính dự đoán cholesterol.

Dữ liệu health.csv có ba cột: age (tuổi), bmi (chỉ số BMI), chol (cholesterol).

Ba trường hợp cần phân tích:
    1. chol = f(age)            -> hồi quy đơn biến theo tuổi
    2. chol = f(bmi)            -> hồi quy đơn biến theo BMI
    3. chol = f(age, bmi)       -> hồi quy hai biến
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "health.csv"

CASES = {
    "Trường hợp 1: chol = f(tuổi)": ["age"],
    "Trường hợp 2: chol = f(BMI)": ["bmi"],
    "Trường hợp 3: chol = f(tuổi, BMI)": ["age", "bmi"],
}

# Bảng phân loại BMI theo tài liệu của đề bài.
# Mỗi phần tử: (ngưỡng trên không bao gồm, nhóm, mức nguy cơ sức khỏe)
BMI_CHART = [
    (18.5, "Thiếu cân", "Thấp"),
    (25.0, "Bình thường", "Trung bình"),
    (30.0, "Thừa cân", "Tăng nhẹ"),
    (35.0, "Béo phì độ I", "Vừa"),
    (40.0, "Béo phì độ II", "Nặng"),
    (float("inf"), "Béo phì độ III", "Rất nặng"),
]


def load_data(path=DATA_FILE):
    return pd.read_csv(path)


def _fit(df, features):
    """Huấn luyện một mô hình và trả về (model, các chỉ số đánh giá)."""
    X = df[features].values
    y = df["chol"].values
    model = LinearRegression().fit(X, y)
    pred = model.predict(X)
    metrics = {
        "Biến đầu vào": ", ".join(features),
        "Hệ số chặn": round(float(model.intercept_), 4),
        "Hệ số góc": {f: round(float(c), 4) for f, c in zip(features, model.coef_)},
        "R²": round(float(r2_score(y, pred)), 4),
        "RMSE": round(float(np.sqrt(mean_squared_error(y, pred))), 4),
    }
    return model, metrics


@lru_cache(maxsize=1)
def trained_models():
    """Huấn luyện ba mô hình một lần và lưu lại (cache)."""
    df = load_data()
    models = {}
    for name, features in CASES.items():
        models[name] = _fit(df, features)[0]
    return models


def analysis():
    """Ma trận tương quan và kết quả ba trường hợp hồi quy."""
    df = load_data()
    corr = df[["age", "bmi", "chol"]].corr().round(3)
    cases = {name: _fit(df, features)[1] for name, features in CASES.items()}
    return {
        "n": int(len(df)),
        "correlation": {
            "labels": ["Tuổi", "BMI", "Cholesterol"],
            "matrix": corr.values.tolist(),
        },
        "cases": cases,
    }


def bmi(height_cm, weight_kg):
    """BMI = cân nặng (kg) / (chiều cao (m))^2, cùng với nhóm phân loại."""
    value = weight_kg / (height_cm / 100) ** 2
    for upper, group, risk in BMI_CHART:
        if value < upper:
            return {"bmi": round(value, 1), "nhóm": group, "nguy cơ": risk}
    return {"bmi": round(value, 1), "nhóm": BMI_CHART[-1][1], "nguy cơ": BMI_CHART[-1][2]}


def predict_cholesterol(height_cm, weight_kg, age):
    """Dự đoán cholesterol: từ chiều cao, cân nặng tính BMI, rồi dùng mô hình 3."""
    info = bmi(height_cm, weight_kg)
    model = trained_models()["Trường hợp 3: chol = f(tuổi, BMI)"]
    predicted = float(model.predict([[age, info["bmi"]]])[0])
    return {**info, "tuổi": age, "cholesterol dự đoán": round(predicted, 2)}


def dataset():
    """Toàn bộ dữ liệu huấn luyện, dùng để vẽ điểm trên biểu đồ tương tác."""
    df = load_data()
    return {"age": df["age"].tolist(), "bmi": df["bmi"].tolist(), "chol": df["chol"].tolist()}


def predict_all(height_cm, weight_kg, age):
    """Dự đoán theo cả ba trường hợp cùng lúc: đây là dữ liệu cho widget trực tiếp.

    Từ chiều cao và cân nặng tính BMI. Trường hợp 1 chỉ dùng tuổi,
    trường hợp 2 chỉ dùng BMI, trường hợp 3 dùng cả hai.
    """
    info = bmi(height_cm, weight_kg)
    models = trained_models()
    b = info["bmi"]
    names = list(CASES)
    preds = {
        names[0]: float(models[names[0]].predict([[age]])[0]),
        names[1]: float(models[names[1]].predict([[b]])[0]),
        names[2]: float(models[names[2]].predict([[age, b]])[0]),
    }
    return {
        **info,
        "tuổi": age,
        "dự đoán": {name: round(value, 2) for name, value in preds.items()},
        "cholesterol dự đoán": round(preds[names[2]], 2),
    }
