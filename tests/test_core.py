"""Kiểm thử nhanh phần tính toán của bốn câu.

Chạy:  python -m pytest -q     (hoặc: python tests/test_core.py)
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import brownian, cholesterol, macro, stocks


def test_reflect_keeps_points_inside_box():
    pts = np.array([5.5, -6.2, 0.3, 11.0, -11.0])
    out = brownian.reflect(pts, box=5.0)
    assert np.allclose(out, [4.5, -3.8, 0.3, -1.0, 1.0])


def test_particles_never_leave_box():
    traj = brownian.simulate(n_particles=20, n_steps=300, seed=1)
    assert traj.shape == (301, 20, 3)
    assert np.all(np.abs(traj) <= brownian.BOX_HALF + 1e-9)


def test_stock_summary_and_bad_input():
    df = stocks.load_prices()
    assert df.shape[1] == 7
    info = stocks.summary(df, ticker=1, start=1, end=100)
    assert info["Số ngày"] == 100
    try:
        stocks.series(df, ticker=99)
        raise AssertionError("phải báo lỗi khi mã không tồn tại")
    except ValueError:
        pass


def test_bmi_categories():
    assert cholesterol.bmi(170, 70)["nhóm"] == "Bình thường"
    assert cholesterol.bmi(160, 95)["nhóm"] == "Béo phì độ II"


def test_macro_merge_years():
    m = macro.merged()
    assert m["year"].min() == 1996 and m["year"].max() == 2024
    assert len(m) == 29


def test_step_statistics_match_numpy():
    traj = brownian.simulate(n_particles=12, n_steps=50, seed=4)
    st = brownian.step_statistics(traj)
    assert np.allclose(st["mean_xyz"][-1], traj[-1].mean(axis=0))
    assert np.allclose(st["median_xyz"][-1], np.median(traj[-1], axis=0))
    assert np.all(st["inside"] == 12)


def test_predict_all_returns_three_models():
    out = cholesterol.predict_all(170, 70, 45)
    assert set(out["dự đoán"]) == set(cholesterol.CASES)
    assert out["cholesterol dự đoán"] == out["dự đoán"]["Trường hợp 3: chol = f(tuổi, BMI)"]


def test_extended_macro_summary_has_tests():
    e = macro.extended_summary()
    assert 0 <= e["pearson_p"] <= 1
    assert len(e["lag"]) == 4 and len(e["periods"]) == 4


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
