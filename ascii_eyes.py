from pathlib import Path
import random
import sys

import cv2
import numpy as np
import pygame

# --- Configuration ---
DEFAULT_VIDEO_PATH = Path(__file__).resolve().parent / "eyes.mp4"
COLS = 140                # Number of ASCII characters horizontally
CELL_W = 8                # Width of each character cell (pixels)
CELL_H = 12               # Height of each character cell (pixels)
DEFAULT_FPS = 30
INTRO_DURATION = 2.5      # Seconds for the scatter-to-eyes intro animation
AUTO_CROP_BARS = True     # Remove solid black letterbox/pillarbox bars
BAR_THRESHOLD = 2.0       # Mean brightness threshold for detecting active rows/cols
SCREEN_MARGIN = 0.88      # Max fraction of display width/height the window may occupy

# Dark-to-bright ASCII characters
ASCII_CHARS = " .:-=+*#%@"


def detect_active_bounds(path, threshold=BAR_THRESHOLD):
    """Scans the video and returns (top, bottom, left, right) excluding black bars."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    row_active = None
    col_active = None
    frame_h = frame_w = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if row_active is None:
            frame_h, frame_w = gray.shape
            row_active = np.zeros(frame_h, dtype=bool)
            col_active = np.zeros(frame_w, dtype=bool)

        row_active |= gray.mean(axis=1) > threshold
        col_active |= gray.mean(axis=0) > threshold

    cap.release()

    if row_active is None:
        print("Error: No frames found in video.")
        sys.exit(1)

    rows = np.where(row_active)[0]
    cols = np.where(col_active)[0]
    if rows.size == 0 or cols.size == 0:
        return 0, frame_h, 0, frame_w

    return int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1


def compute_grid_size(frame_w, frame_h, cols, cell_w, cell_h, max_w, max_h):
    """Computes (cols, rows, cell_w, cell_h, font_size) fitted inside max_w x max_h."""
    aspect_ratio = frame_h / frame_w
    rows = max(1, int(aspect_ratio * cols * (cell_w / cell_h)))
    win_w = cols * cell_w
    win_h = rows * cell_h

    scale = min(1.0, max_w / win_w, max_h / win_h)
    if scale < 1.0:
        cell_w = max(4, int(cell_w * scale))
        cell_h = max(6, int(cell_h * scale))
        rows = max(1, int(aspect_ratio * cols * (cell_w / cell_h)))
        # Ensure scaled window still fits cleanly inside max_w x max_h
        while cols * cell_w > max_w or rows * cell_h > max_h:
            if cols <= 40:
                break
            cols -= 4
            rows = max(1, int(aspect_ratio * cols * (cell_w / cell_h)))

    font_size = max(6, cell_h)
    return cols, rows, cell_w, cell_h, font_size


def load_video_frames(path, cols, cell_w, cell_h, max_w, max_h):
    """Loads video frames, optionally crops black bars, and maps them to ASCII indices."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        fps = DEFAULT_FPS
    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    if AUTO_CROP_BARS:
        top, bottom, left, right = detect_active_bounds(path)
    else:
        top, bottom, left, right = 0, frame_h, 0, frame_w

    crop_h = bottom - top
    crop_w = right - left
    cols, rows, cell_w, cell_h, font_size = compute_grid_size(
        crop_w, crop_h, cols, cell_w, cell_h, max_w, max_h
    )

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    resized_frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cropped = gray[top:bottom, left:right]
        resized_frames.append(cv2.resize(cropped, (cols, rows), interpolation=cv2.INTER_AREA))

    cap.release()

    if not resized_frames:
        print("Error: No frames found in video.")
        sys.exit(1)

    small_frames = np.stack(resized_frames, axis=0)
    del resized_frames

    # Fixed contrast range for the whole video (prevents flickering)
    lo = float(np.percentile(small_frames, 5))
    hi = float(np.percentile(small_frames, 95))
    if hi - lo < 1e-5:
        hi = lo + 1.0

    num_chars = len(ASCII_CHARS) - 1
    normalized = np.clip((small_frames.astype(np.float32) - lo) / (hi - lo), 0.0, 1.0)
    ascii_frames = (normalized * num_chars).astype(np.uint8)

    meta = {
        "fps": fps,
        "cols": cols,
        "rows": rows,
        "cell_w": cell_w,
        "cell_h": cell_h,
        "font_size": font_size,
        "crop": (top, bottom, left, right),
        "orig_size": (crop_w, crop_h),
    }
    return ascii_frames, meta


def main():
    video_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_VIDEO_PATH

    pygame.init()
    display_info = pygame.display.Info()
    max_w = int(display_info.current_w * SCREEN_MARGIN) if display_info.current_w > 0 else 1280
    max_h = int(display_info.current_h * SCREEN_MARGIN) if display_info.current_h > 0 else 720

    print(f"Loading and processing '{video_path}'...")
    ascii_frames, meta = load_video_frames(video_path, COLS, CELL_W, CELL_H, max_w, max_h)

    cols = meta["cols"]
    rows = meta["rows"]
    cell_w = meta["cell_w"]
    cell_h = meta["cell_h"]
    fps = meta["fps"]
    win_w = cols * cell_w
    win_h = rows * cell_h

    print(
        f"Loaded {len(ascii_frames)} frames @ {fps:.2f} fps | "
        f"Grid: {cols}x{rows} | Window: {win_w}x{win_h}px"
    )

    screen = pygame.display.set_mode((win_w, win_h))
    pygame.display.set_caption("ASCII Eyes")
    clock = pygame.time.Clock()

    # Load a monospace font
    font = pygame.font.SysFont("consolas,courier,monospace", meta["font_size"], bold=True)

    # Pre-render each ASCII character surface for fast drawing
    char_surfaces = [
        font.render(ch, True, (240, 240, 240)) for ch in ASCII_CHARS
    ]

    # Prepare random starting positions for the intro scatter animation
    first_frame = ascii_frames[0]
    nz_r, nz_c = np.nonzero(first_frame)
    particles = [
        (
            random.randint(-50, win_w + 50),
            random.randint(-50, win_h + 50),
            int(c) * cell_w,
            int(r) * cell_h,
            int(first_frame[r, c]),
        )
        for r, c in zip(nz_r, nz_c)
    ]

    # Precompute pixel coordinates for fast batch blitting
    xs = [c * cell_w for c in range(cols)]
    ys = [r * cell_h for r in range(rows)]

    running = True
    frame_idx = 0
    elapsed = 0.0

    while running:
        dt = min(clock.tick(fps) / 1000.0, 0.1)
        elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen.fill((5, 5, 5))  # Near-black background

        if elapsed < INTRO_DURATION:
            # Ease-out cubic interpolation for the scatter-to-target intro
            t = min(elapsed / INTRO_DURATION, 1.0)
            ease = 1.0 - (1.0 - t) ** 3
            blit_list = [
                (
                    char_surfaces[char_idx],
                    (int(sx + (tx - sx) * ease), int(sy + (ty - sy) * ease)),
                )
                for sx, sy, tx, ty, char_idx in particles
            ]
            screen.blits(blit_list, doreturn=False)
        else:
            # Play the looping ASCII video
            grid = ascii_frames[frame_idx]
            rows_idx, cols_idx = np.nonzero(grid)
            vals = grid[rows_idx, cols_idx]
            blit_list = [
                (char_surfaces[int(v)], (xs[int(c)], ys[int(r)]))
                for r, c, v in zip(rows_idx, cols_idx, vals)
            ]
            screen.blits(blit_list, doreturn=False)
            frame_idx = (frame_idx + 1) % len(ascii_frames)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
