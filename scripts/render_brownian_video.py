"""Render video mô phỏng chuyển động Brown, giống hệt bản demo trên trang web.

Mặc định: 6 phút (360 giây), 20 khung hình mỗi giây, khung 1280 x 604.
Mỗi khung là đúng một bước mô phỏng, nên tốc độ bằng tốc độ mặc định của trang web.

Quy trình gồm hai bước:
  1. Vẽ từng khung thành ảnh PNG trong build/frames, theo từng đợt.
     Nếu dừng giữa chừng, chạy lại sẽ bỏ qua các khung đã có.
  2. Ghép các ảnh thành MP4 (H.264, yuv420p) bằng ffmpeg.

Chạy từ thư mục gốc dự án:
    python scripts/render_brownian_video.py
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from app.services.brownian import simulate  # noqa: E402
from brownian_scene import BrownianScene  # noqa: E402

SEED = 8
PARTICLES = 30


def frames_ready(frames_dir, start, end):
    return all((frames_dir / f"{f:05d}.png").exists() for f in range(start, end))


def main():
    ap = argparse.ArgumentParser(description="Render video mô phỏng Brown giống bản demo")
    ap.add_argument("--seconds", type=int, default=360, help="độ dài video, từ 300 đến 900 giây")
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--chunk", type=int, default=600, help="số khung mỗi đợt")
    ap.add_argument("--frames", default=str(ROOT / "build" / "frames"))
    ap.add_argument("--out", default=str(ROOT / "app" / "static" / "video" / "brownian_demo.mp4"))
    ap.add_argument("--crf", type=int, default=23, help="chất lượng: số nhỏ hơn thì nét hơn, file to hơn")
    args = ap.parse_args()

    if not 300 <= args.seconds <= 900:
        sys.exit("Độ dài video phải từ 300 giây (5 phút) đến 900 giây (15 phút).")
    if shutil.which("ffmpeg") is None:
        sys.exit("Chưa tìm thấy ffmpeg. Cài ffmpeg theo README mục 5 rồi chạy lại.")

    total = args.seconds * args.fps
    frames_dir = Path(args.frames)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # Bước 1: vẽ khung hình theo đợt
    scene = None
    for start in range(0, total, args.chunk):
        end = min(start + args.chunk, total)
        if frames_ready(frames_dir, start, end):
            print(f"Bỏ qua khung {start} đến {end - 1}: đã có.", flush=True)
            continue
        if scene is None:
            traj = simulate(PARTICLES, total - 1, seed=SEED)
            scene = BrownianScene(traj, fps=args.fps)
        print(f"Đang vẽ khung {start} đến {end - 1} ...", flush=True)
        for f in range(start, end):
            scene.save_frame(f, frames_dir / f"{f:05d}.png")
    if scene is not None:
        scene.close()

    if not frames_ready(frames_dir, 0, total):
        sys.exit("Thiếu khung hình. Chạy lại lệnh để vẽ nốt phần còn thiếu.")

    # Bước 2: ghép thành MP4
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    print("Đang ghép thành video ...", flush=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(args.fps), "-i", str(frames_dir / "%05d.png"),
        "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ], check=True)
    print(f"Xong: {out}", flush=True)


if __name__ == "__main__":
    main()
