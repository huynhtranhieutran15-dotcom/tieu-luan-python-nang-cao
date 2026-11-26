"""Vẽ một khung hình của mô phỏng chuyển động Brown, giống hệt canvas trong trang web.

Mọi thông số và công thức được lấy từ app/static/js/brownian.js và app/static/css/style.css:
  - phép chiếu 3D (phối cảnh CAMERA = 18, góc nhìn quay 0,12 rad mỗi giây)
  - bảng màu 10 màu hồng tím, vệt 60 bước với độ mờ và độ dày tăng dần
  - hộp kín có mặt trong suốt, ba hình chiếu xy, yz, xz, chú thích tọa độ
  - nền tối gradient và lớp bụi trắng trôi chậm (chu kỳ 70 giây)

Toạ độ vẽ là toạ độ pixel của khung 1280 x 604, gốc ở góc trên bên trái.
"""

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch  # noqa: E402

from app.services.brownian import BOX_HALF  # noqa: E402

# ---- Kích thước khung: đúng bằng khung .lab của trang web ----
W, H = 1280, 604
DPI = 100
LAB_PAD = 16          # viền 2 px + đệm 14 px
GAP = 26              # khoảng cách hai cột
ROW_GAP = 10          # khoảng cách ba hình chiếu
MAIN_FR, SIDE_FR = 1.65, 1.0

# ---- Thông số mô phỏng và hiển thị, đồng bộ với brownian.js ----
PALETTE = ["#FF5FA2", "#8B5CF6", "#D946EF", "#7C5CFF", "#FF8AC4",
           "#A855F7", "#F472B6", "#6D28D9", "#EC4899", "#C084FC"]
TRAIL = 60
CAMERA = 18.0
PITCH_BASE = 0.42
YAW0 = 0.6
YAW_RATE = 0.12       # radian mỗi giây video
K_FACTOR = 0.5        # min(w, h) * 0.5
PROJ_PAD = 26
BG_TOP, BG_BOTTOM = (0x1B, 0x0F, 0x2E), (0x0E, 0x08, 0x20)
DRIFT_SECONDS = 70    # chu kỳ trôi của lớp bụi
DUST_LAYERS = [      # (ô lặp, tâm chấm trong ô, bán kính, độ mờ, vị trí đầu, vị trí cuối)
    ((53, 47), (26.5, 23.5), 0.8, 0.55, (7, 11), (60, -40)),
    ((29, 31), (14.5, 15.5), 0.6, 0.28, (13, 5), (-30, 50)),
]

INK = "#2B1840"
TEXT = "#EDE7FF"


def _px(v):
    """Đổi pixel sang điểm (pt) cho matplotlib, ở DPI đã chọn."""
    return v * 72.0 / DPI


def _rgba(hex_color, alpha=1.0):
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, alpha)


def project(p, yaw, pitch, fx, fy, w, h):
    """Công thức chiếu y hệt hàm project() trong brownian.js.

    p có shape (..., 3). Trả về (x, y, depth) cùng shape với p[..., 0].
    """
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x1 = p[..., 0] * cy - p[..., 1] * sy
    y1 = p[..., 0] * sy + p[..., 1] * cy
    y2 = y1 * cp - p[..., 2] * sp
    z2 = y1 * sp + p[..., 2] * cp
    depth = CAMERA - y2
    k = min(w, h) * K_FACTOR
    x = w / 2 + fx + x1 * k / depth
    y = h / 2 + fy - z2 * k / depth
    return x, y, depth


def gradient_background():
    """Nền gradient 160 độ của .lab, tính theo đúng quy tắc CSS."""
    theta = math.radians(160)
    sx, cy_ = math.sin(theta), -math.cos(theta)
    length = abs(W * sx) + abs(H * cy_)
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    t = ((xs - W / 2) * sx + (ys - H / 2) * cy_) / length + 0.5
    t = np.clip(t, 0, 1)[..., None]
    top = np.array(BG_TOP) / 255
    bottom = np.array(BG_BOTTOM) / 255
    return top * (1 - t) + bottom * t


def dust_points(layer, sec):
    """Vị trí các chấm bụi tại thời điểm sec, theo lặp ô và trôi chậm."""
    (tw, th), (cx, cy), _, _, start, end = layer
    f = (sec % DRIFT_SECONDS) / DRIFT_SECONDS
    px = start[0] + (end[0] - start[0]) * f
    py = start[1] + (end[1] - start[1]) * f
    xs = np.arange((px + cx) % tw - tw, W + tw, tw)
    ys = np.arange((py + cy) % th - th, H + th, th)
    X, Y = np.meshgrid(xs, ys)
    return np.column_stack([X.ravel(), Y.ravel()])


class BrownianScene:
    """Một khung vẽ dùng lại cho mọi khung hình của video."""

    def __init__(self, traj, fps):
        self.traj = traj
        self.fps = fps
        self.n = traj.shape[1]
        self.rgb = np.array([_rgba(PALETTE[i % len(PALETTE)])[:3] for i in range(self.n)])
        self.fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_axis_off()
        self.ax.imshow(gradient_background(), extent=(0, W, H, 0), aspect="auto", zorder=0)
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(H, 0)

        # bụi nền
        self.dust = []
        for layer in DUST_LAYERS:
            sc = self.ax.scatter([], [], s=(2 * layer[2] * 0.72) ** 2,
                                 c=[(1, 1, 1, layer[3])], linewidths=0, zorder=1)
            self.dust.append(sc)

        self._layout()
        self._static()
        self.dynamic = []

    # ----- bố cục theo CSS -----

    def _layout(self):
        inner_w = W - 2 * LAB_PAD
        col = inner_w - GAP
        self.main_w = col * MAIN_FR / (MAIN_FR + SIDE_FR)
        self.side_w = col - self.main_w
        self.main_h = H - 2 * LAB_PAD
        self.row_h = (self.main_h - 2 * ROW_GAP) / 3
        self.side_x = LAB_PAD + self.main_w + GAP
        self.row_y = [LAB_PAD + i * (self.row_h + ROW_GAP) for i in range(3)]

        self.panels = [
            dict(name="xy", a=0, b=1, x=self.side_x, y=self.row_y[0]),
            dict(name="yz", a=1, b=2, x=self.side_x, y=self.row_y[1]),
            dict(name="xz", a=0, b=2, x=self.side_x, y=self.row_y[2]),
        ]

    def _static(self):
        """Các phần không đổi theo thời gian: khung hình chiếu, lưới, nhãn, chú thích."""
        ax = self.ax
        for pnl in self.panels:
            px0, py0 = pnl["x"], pnl["y"]
            w, h = self.side_w, self.row_h
            size = min(w, h) - 2 * PROJ_PAD
            ox, oy = (w - size) / 2, (h - size) / 2
            pnl.update(ox=ox, oy=oy, size=size)

            ax.add_patch(FancyBboxPatch((px0, py0), w, h, boxstyle="round,pad=0,rounding_size=10",
                                        fill=False, edgecolor=_rgba("#C8BEFF", 0.35), linewidth=_px(1), zorder=2))
            ax.text(px0 + w / 2, py0 + 4, pnl["name"], ha="center", va="top",
                    fontsize=_px(14.4), fontweight="bold", color=TEXT, zorder=6)

            def X(v, ox=ox, px0=px0, size=size):
                return px0 + ox + (v + BOX_HALF) / (2 * BOX_HALF) * size

            def Y(v, oy=oy, py0=py0, size=size):
                return py0 + oy + (BOX_HALF - v) / (2 * BOX_HALF) * size

            grid = []
            for v in (-BOX_HALF / 2, 0, BOX_HALF / 2):
                grid.append([(X(v), py0 + oy), (X(v), py0 + oy + size)])
                grid.append([(px0 + ox, Y(v)), (px0 + ox + size, Y(v))])
            ax.add_collection(LineCollection(grid, colors=[_rgba("#E6E1FF", 0.22)],
                                             linewidths=_px(1), linestyles=(0, (_px(2), _px(3))), zorder=3))
            ax.add_patch(FancyBboxPatch((px0 + ox, py0 + oy), size, size, boxstyle="square,pad=0",
                                        fill=False, edgecolor=_rgba("#C8BEFF", 0.7), linewidth=_px(1), zorder=4))
            for v in (-BOX_HALF, 0, BOX_HALF):
                ax.text(X(v), py0 + oy + size + 14, str(int(v)), ha="center", va="baseline",
                        fontsize=_px(11), color=TEXT, zorder=6)
                ax.text(px0 + ox - 5, Y(v) + 4, str(int(v)), ha="right", va="baseline",
                        fontsize=_px(11), color=TEXT, zorder=6)
            ax.text(px0 + ox, py0 + oy - 8, pnl["name"], ha="left", va="baseline",
                    fontsize=_px(13), fontweight="bold", color=TEXT, zorder=6)
            pnl["X"], pnl["Y"] = X, Y

        # chú thích tọa độ: dùng cùng kiểu với .coord-legend trong trang web
        self.legend_items = []
        n = self.n
        picks = list(dict.fromkeys([0, int(n * 0.3), int(n * 0.6), n - 1]))
        self.picks = picks
        avail = self.main_w - 20
        widths = []
        probe = ax.text(0, 0, "Hạt 30: (-5.00, -5.00, -5.00)", fontsize=_px(13.6), color=TEXT)
        self.fig.canvas.draw()
        tw = probe.get_window_extent(renderer=self.fig.canvas.get_renderer()).width
        probe.remove()
        pill_w = tw + 8 + 11 + 8 + 8 + 8
        pill_h = 22
        rows, row, row_w = [], [], 0
        for i in picks:
            if row and row_w + pill_w > avail:
                rows.append(row)
                row, row_w = [], 0
            row.append(i)
            row_w += pill_w + 16
        if row:
            rows.append(row)
        bottom = LAB_PAD + self.main_h - 8
        total_h = len(rows) * pill_h + (len(rows) - 1) * 4
        top = bottom - total_h
        for r_idx, row in enumerate(rows):
            x = LAB_PAD + 10
            y = top + r_idx * (pill_h + 4)
            for i in row:
                ax.add_patch(FancyBboxPatch((x, y), pill_w, pill_h,
                                            boxstyle=f"round,pad=0,rounding_size={pill_h / 2}",
                                            facecolor=(18 / 255, 10 / 255, 36 / 255, 0.6),
                                            edgecolor="none", zorder=7))
                ax.add_patch(Circle((x + 8 + 5.5, y + pill_h / 2), 5.5, facecolor=_rgba(PALETTE[i % 10]),
                                    edgecolor=_rgba(INK), linewidth=_px(1.5), zorder=8))
                txt = ax.text(x + 8 + 11 + 8, y + pill_h / 2, "", ha="left", va="center",
                              fontsize=_px(13.6), color=TEXT, zorder=8)
                self.legend_items.append((i, txt))
                x += pill_w + 16

    # ----- từng khung -----

    def _trail_segments(self, xs, ys, w0, w1):
        """Đoạn vệt của mọi hạt từ mảng tọa độ (số đoạn + 1, số hạt).

        Độ mờ và độ dày tăng dần về phía đầu vệt, đúng như brownian.js.
        """
        seg_n = xs.shape[0] - 1
        n = xs.shape[1]
        starts = np.stack([xs[:-1], ys[:-1]], axis=-1)        # (seg_n, n, 2)
        ends = np.stack([xs[1:], ys[1:]], axis=-1)
        seg = np.stack([starts, ends], axis=2)                 # (seg_n, n, 2, 2)
        seg = seg.transpose(1, 0, 2, 3).reshape(-1, 2, 2)      # theo từng hạt, rồi theo bước
        a = (np.arange(seg_n) + 1) / (seg_n + 1)
        alpha = np.tile(0.15 + 0.85 * a, n)
        colors = np.column_stack([np.repeat(self.rgb, seg_n, axis=0), alpha])
        widths = np.tile(_px(w0 + w1 * a), n)
        return seg, colors, widths

    def _clear(self):
        for artist in self.dynamic:
            artist.remove()
        self.dynamic = []

    def draw_frame(self, idx):
        """Vẽ khung thứ idx (bước idx của mô phỏng), trả về figure."""
        self._clear()
        ax = self.ax
        sec = idx / self.fps

        # bụi nền trôi chậm
        for sc, layer in zip(self.dust, DUST_LAYERS):
            sc.set_offsets(dust_points(layer, sec))

        yaw = YAW0 + YAW_RATE * sec
        pitch = PITCH_BASE + math.sin(sec * 0.4) * 0.08
        fx = math.sin(sec * 0.55) * 5
        fy = math.sin(sec * 0.9) * 7

        # ---- khối 3D ----
        cw, ch = self.main_w, self.main_h
        ox0, oy0 = LAB_PAD, LAB_PAD
        B = BOX_HALF
        corners = np.array([[x, y, z] for x in (-B, B) for y in (-B, B) for z in (-B, B)], float)
        cx, cy, cd = project(corners, yaw, pitch, fx, fy, cw, ch)
        cx = cx + ox0
        cy = cy + oy0

        faces = []
        for bit in (4, 2, 1):
            for value in (0, bit):
                idxs = [i for i in range(8) if (i & bit) == value]
                # thứ tự vòng quanh mặt
                others = [b for b in (4, 2, 1) if b != bit]
                ring = [0, others[0], others[0] | others[1], others[1]]
                base = value
                order = [base | r for r in ring]
                # chuyển chỉ số bit thành chỉ số đỉnh thực
                order = [i for i in order if i in idxs]
                faces.append((float(np.mean(cd[idxs])), order))
        faces.sort(key=lambda f: -f[0])            # xa nhất vẽ trước
        polys = [np.column_stack([cx[o], cy[o]]) for _, o in faces]
        self.dynamic.append(ax.add_collection(PolyCollection(
            polys, facecolors=[_rgba("#8B5CF6", 0.09)] * len(polys), edgecolors="none", zorder=3.1)))

        edges = []
        for i in range(8):
            for bit in (4, 2, 1):
                j = i | bit
                if j != i:
                    edges.append([(cx[i], cy[i]), (cx[j], cy[j])])
        self.dynamic.append(ax.add_collection(LineCollection(
            edges, colors=[_rgba("#C8BEFF", 0.7)], linewidths=_px(1.2), zorder=3.2)))

        # ---- vệt và đầu vệt của mọi hạt: gộp thành một tập để vẽ nhanh ----
        start = max(0, idx - TRAIL)
        seg_n = idx - start
        cols_all = [PALETTE[i % len(PALETTE)] for i in range(self.n)]
        head = self.traj[idx]
        hx, hy, _ = project(head, yaw, pitch, fx, fy, cw, ch)
        if seg_n > 0:
            pts = self.traj[start:idx + 1]
            px_, py_, _ = project(pts, yaw, pitch, fx, fy, cw, ch)
            px_ = px_ + ox0
            py_ = py_ + oy0
            segs, colors, widths = self._trail_segments(px_, py_, 0.8, 1.6)
            self.dynamic.append(ax.add_collection(LineCollection(
                segs, colors=colors, linewidths=widths, zorder=4)))
        self.dynamic.append(ax.scatter(hx + ox0, hy + oy0, s=(2 * 3.4 * 0.72) ** 2,
                                       c=[_rgba(c) for c in cols_all], linewidths=0, zorder=4.5))

        # ---- ba hình chiếu ----
        for pnl in self.panels:
            X, Y = pnl["X"], pnl["Y"]
            a, b = pnl["a"], pnl["b"]
            if seg_n > 0:
                pts2 = self.traj[start:idx + 1]
                segs, colors, widths = self._trail_segments(X(pts2[:, :, a]), Y(pts2[:, :, b]), 0.8, 1.2)
                self.dynamic.append(ax.add_collection(LineCollection(
                    segs, colors=colors, linewidths=widths, zorder=4)))
            hp = self.traj[idx]
            self.dynamic.append(ax.scatter(X(hp[:, a]), Y(hp[:, b]), s=(2 * 2.8 * 0.72) ** 2,
                                           c=[_rgba(c) for c in cols_all], linewidths=0, zorder=4.5))

        # ---- chú thích tọa độ ----
        for i, txt in self.legend_items:
            p = self.traj[idx, i]
            txt.set_text(f"Hạt {i + 1}: ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")

        return self.fig

    def save_frame(self, idx, path):
        self.draw_frame(idx)
        self.fig.savefig(path, dpi=DPI, facecolor=self.fig.get_facecolor(),
                         pil_kwargs={"compress_level": 1})

    def close(self):
        plt.close(self.fig)
