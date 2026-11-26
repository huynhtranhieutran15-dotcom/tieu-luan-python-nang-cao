"""Câu 1: Mô phỏng chuyển động Brown của các hạt bụi trong một hộp kín.

Ý tưởng:
- Mỗi hạt bụi thực hiện một bước ngẫu nhiên (random walk) ở mỗi thời điểm:
      x(t + 1) = x(t) + N(0, sigma^2)     (theo từng trục x, y, z)
- Hộp là khối vuông [-BOX_HALF, BOX_HALF]^3.
- Điều kiện biên: khi hạt chạm thành hộp thì PHẢN XẠ (đảo chiều phần vượt ra),
  nên hạt không bao giờ bay ra khỏi hộp.
"""

import numpy as np

BOX_HALF = 5.0  # hộp là [-5, 5] x [-5, 5] x [-5, 5]


def reflect(pos, box=BOX_HALF):
    """Phản xạ các điểm để chúng nằm trong [-box, box].

    Mẹo: dịch về [0, 4*box) rồi "gấp" lại bằng hàm tam giác,
    cách này đúng cả khi bước nhảy lớn hơn kích thước hộp.
    """
    period = 4.0 * box
    shifted = np.mod(pos + box, period)            # thuộc [0, 4*box)
    folded = np.where(shifted > 2.0 * box, period - shifted, shifted)  # thuộc [0, 2*box]
    return folded - box                            # thuộc [-box, box]


def simulate(n_particles=30, n_steps=400, sigma=0.15, seed=None, box=BOX_HALF):
    """Trả về mảng vị trí có shape (n_steps + 1, n_particles, 3).

    Tham số:
        n_particles: số hạt bụi.
        n_steps: số bước thời gian.
        sigma: độ lệch chuẩn của mỗi bước nhảy (càng lớn hạt càng "rung" mạnh).
        seed: hạt giống ngẫu nhiên để tái lập kết quả (None = mỗi lần một kết quả mới).
    """
    if n_particles < 1 or n_steps < 1:
        raise ValueError("Số hạt và số bước phải lớn hơn 0.")

    rng = np.random.default_rng(seed)
    traj = np.empty((n_steps + 1, n_particles, 3))

    pos = rng.uniform(-box / 2, box / 2, size=(n_particles, 3))  # vị trí ban đầu trong hộp
    traj[0] = pos

    for t in range(1, n_steps + 1):
        pos = pos + rng.normal(0.0, sigma, size=pos.shape)        # bước ngẫu nhiên
        pos = reflect(pos, box)                                   # điều kiện biên
        traj[t] = pos

    return traj


def mean_distance_from_start(traj):
    """Khoảng cách trung bình của các hạt tới vị trí xuất phát, theo từng bước."""
    displacement = traj - traj[0]
    return np.linalg.norm(displacement, axis=2).mean(axis=1)


def step_statistics(traj):
    """Thống kê của tất cả hạt ở từng bước thời gian (NumPy).

    Trả về dict các mảng theo bước:
        mean_xyz, median_xyz, std_xyz: shape (T, 3) — trung bình, trung vị, độ lệch chuẩn từng trục
        dist_mean, dist_median: shape (T,) — khoảng cách trung bình/trung vị tới vị trí xuất phát
        inside: shape (T,) — số hạt nằm trong hộp (luôn bằng số hạt nếu điều kiện biên đúng)
    """
    mean_xyz = traj.mean(axis=1)
    median_xyz = np.median(traj, axis=1)
    std_xyz = traj.std(axis=1)
    dist = np.linalg.norm(traj - traj[0], axis=2)          # (T, N)
    inside = np.sum(np.all(np.abs(traj) <= BOX_HALF + 1e-9, axis=2), axis=1)
    return {
        "mean_xyz": mean_xyz,
        "median_xyz": median_xyz,
        "std_xyz": std_xyz,
        "dist_mean": dist.mean(axis=1),
        "dist_median": np.median(dist, axis=1),
        "inside": inside,
    }


def distance_histogram(traj, step, bins=8):
    """Phân bố khoảng cách tới vị trí xuất phát tại một bước: (số hạt mỗi khoảng, cận của khoảng)."""
    dist = np.linalg.norm(traj[step] - traj[0], axis=1)
    counts, edges = np.histogram(dist, bins=bins)
    return counts, edges
