# Video to ASCII (`ASCII Eyes`)

A Python script that converts a video into animated ASCII art rendered in a Pygame window. Playback opens with a particle scatter intro that eases the first frame's characters into place, then loops the converted video continuously.

## Features

- **CLI or default video input** — plays `eyes.mp4` by default, or any video path passed as a command-line argument.
- **Automatic black-bar cropping** — scans the video to remove solid black letterbox/pillarbox bars (`AUTO_CROP_BARS`).
- **Display-aware scaling** — preserves the video's aspect ratio for rectangular monospace character cells and scales the grid/cell size to fit within 88% of your display.
- **Flicker-free contrast** — normalizes brightness using a single global 5th–95th percentile range computed across the entire video instead of per frame.
- **Scatter-to-image intro** — animates non-blank characters from random positions into the opening frame over `2.5` seconds using cubic ease-out interpolation.
- **Fast Pygame rendering** — pre-renders ASCII character surfaces, stores quantized frames as `uint8`, skips blank spaces, and batches draws with `screen.blits()`.

## Project Structure

```text
video-to-ascii/
├── ascii_eyes.py     # Main script
├── eyes.mp4          # Default sample video
├── SOURCE CODE.txt   # Earlier standalone reference version
└── README.md
```

> **Note:** `SOURCE CODE.txt` is an earlier version with a hardcoded video path and without auto-cropping, display auto-fitting, or batched blitting. Use `ascii_eyes.py` to run the project.

## Requirements

- Python 3
- [OpenCV (`opencv-python`)](https://pypi.org/project/opencv-python/)
- [NumPy](https://pypi.org/project/numpy/)
- [Pygame](https://pypi.org/project/pygame/)

## Installation

```bash
pip install opencv-python numpy pygame
```

## Usage

Run with the default video (`eyes.mp4` in the same folder as `ascii_eyes.py`):

```bash
python ascii_eyes.py
```

Run with a custom video file:

```bash
python ascii_eyes.py path/to/your_video.mp4
```

### Controls

- **Esc** or close the window — exit playback.

## Configuration

You can customize behavior by editing the constants at the top of `ascii_eyes.py`:

| Constant | Default | Description |
| --- | --- | --- |
| `DEFAULT_VIDEO_PATH` | `Path(__file__).resolve().parent / "eyes.mp4"` | Fallback video path when no CLI argument is provided. |
| `COLS` | `140` | Target horizontal resolution in ASCII characters. |
| `CELL_W` | `8` | Base width of each character cell in pixels. |
| `CELL_H` | `12` | Base height of each character cell in pixels. |
| `DEFAULT_FPS` | `30` | Fallback FPS if the video's frame rate metadata is missing or invalid. |
| `INTRO_DURATION` | `2.5` | Duration (in seconds) of the scatter-to-frame intro animation. |
| `AUTO_CROP_BARS` | `True` | Automatically crop solid black letterbox/pillarbox bars. |
| `BAR_THRESHOLD` | `2.0` | Mean grayscale brightness threshold used to detect active rows/columns. |
| `SCREEN_MARGIN` | `0.88` | Maximum fraction of display width/height the window may occupy. |
| `ASCII_CHARS` | `" .:-=+*#%@"` | Character ramp ordered from darkest (space) to brightest (`@`). |

## How It Works

1. **Detect active bounds** — when `AUTO_CROP_BARS` is enabled, scans frames in grayscale and keeps rows/columns whose mean brightness exceeds `BAR_THRESHOLD`.
2. **Compute grid and window size** — calculates row count using `aspect_ratio * cols * (cell_w / cell_h)` and downscales cell size (and column count if needed) to fit within `SCREEN_MARGIN` of the screen.
3. **Quantize frames** — resizes cropped grayscale frames to `(cols, rows)` with `cv2.INTER_AREA`, computes global 5th/95th percentile intensity bounds, and maps normalized pixels to indices in `ASCII_CHARS`.
4. **Render** — pre-renders bold monospace glyphs (`consolas,courier,monospace`), plays the cubic ease-out intro animation on the first frame, and then loops through `ascii_frames` at the video's native FPS.

## Notes

- All processed frames are loaded into memory up front (`uint8` grid per frame), so very long or high-column videos will take longer to load and use more RAM.
