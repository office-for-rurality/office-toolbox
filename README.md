# Office Toolbox

Office Toolbox is a collection of practical command-line tools maintained by Office for Rurality. The repository is evolving, and tools and documentation may change as the work develops.

## Contents

1. **3DTK Scan Converter** — converts 3DTK `.3d` scans to PLY, LAS, or E57.
2. **Depth Estimation** — creates relative-depth images and video from image, video, or camera input.

## Common structure

Each tool follows the same simple workflow:

- **Input** identifies the source files, folder, stream, or device.
- **Parameters** select the operation and its options.
- **Output** identifies the destination and file format.

Run a tool with `--help` to see its available options.

## Installation

Use Python 3.12. From the repository directory, create and activate a virtual environment, then install the dependencies from `requirements.txt`:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 1. 3DTK Scan Converter

`convert_3dtk.py` converts a folder of 3DTK `.3d` scan files into one point-cloud file per scan. Input coordinates are expected in centimeters. A matching `.frames` file may be supplied alongside a scan. Intensity values are optional, but when present they should be provided for every point.

Example:

```sh
python convert_3dtk.py --input scans --format ply --output exports
```

Parameters:

- `--input` — folder containing `.3d` files.
- `--format` — output format: `ply`, `las`, or `e57`.
- `--output` — destination folder, created when needed.
- `--force` — allow existing output files to be replaced.

The converter expects readable numeric point data with at least three values per point. LAS and E57 output require their respective packages, which are listed in `requirements.txt`. Output coordinates are in meters. LAS intensity values are stored as integers in the supported 16-bit range.

## 2. Depth Estimation

`depth-estimation.py` estimates relative depth for an image or a video source. It can save a colorized result and optionally show a live preview. The model weights may be downloaded the first time the tool runs. Depth values are relative and do not represent measured distance.

Examples:

```sh
python depth-estimation.py --input photo.jpg --mode image --gradient lime --output depth.png
python depth-estimation.py --input video.mp4 --mode video --gradient inferno --output depth.mp4
python depth-estimation.py --input 0 --mode video --preview
```

Parameters:

- `--input` — image path, video path, compatible stream URL, or camera index.
- `--mode` — `image` or `video`.
- `--gradient` — `bw`, `inferno`, `lime`, `viridis`, `magma`, `plasma`, or `turbo`.
- `--output` — PNG/JPG for image mode or MP4 for video mode.
- `--preview` — display the result. Tab switches between the original and depth view; Q or Escape exits.
- `--mirror` — flip frames horizontally.
- `--fps` — set the output MP4 frame rate.
- `--force` — allow an existing output file to be replaced.

Video output is silent. When the source frame rate is unavailable, the tool uses 30 frames per second unless `--fps` is set. Camera processing speed depends on the available hardware and model inference rate.
