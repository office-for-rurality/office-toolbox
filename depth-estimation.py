#!/usr/bin/env python3
"""Estime la profondeur relative d'une image ou d'un flux vidéo."""

import argparse
from pathlib import Path

import cv2
import numpy as np

MODEL = "depth-anything/Depth-Anything-V2-Small-hf"
PALETTES = {
    "inferno": cv2.COLORMAP_INFERNO,
    "viridis": cv2.COLORMAP_VIRIDIS,
    "magma": cv2.COLORMAP_MAGMA,
    "plasma": cv2.COLORMAP_PLASMA,
    "turbo": cv2.COLORMAP_TURBO,
}
WINDOW = "Profondeur | Tab : original | Q : quitter"


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_argument_group("Entrée")
    source.add_argument("--input", required=True, help="Fichier, URL ou indice de caméra")
    source.add_argument("--mode", required=True, choices=["image", "video"])
    process = parser.add_argument_group("Traitement")
    process.add_argument("--gradient", choices=["bw", "lime", *PALETTES], default="inferno")
    process.add_argument("--mirror", action="store_true", help="Inverser horizontalement")
    output = parser.add_argument_group("Sortie")
    output.add_argument("--output", type=Path, help="Image PNG/JPG ou vidéo MP4")
    output.add_argument("--preview", action="store_true", help="Afficher le résultat")
    output.add_argument("--fps", type=float, help="Cadence du MP4")
    output.add_argument("--force", action="store_true", help="Remplacer la sortie existante")
    args = parser.parse_args()
    if not (args.output or args.preview):
        parser.error("Indiquer --output ou --preview")
    if args.fps is not None and not (
        args.mode == "video" and args.output and np.isfinite(args.fps) and args.fps > 0
    ):
        parser.error("--fps exige une cadence positive et une sortie MP4")
    if args.output:
        extensions = [".mp4"] if args.mode == "video" else [".png", ".jpg", ".jpeg"]
        if args.output.suffix.lower() not in extensions:
            parser.error(f"Extensions acceptées : {', '.join(extensions)}")
        if args.output.exists():
            if Path(args.input).exists() and args.output.samefile(args.input):
                parser.error("Entrée et sortie identiques")
            if not args.force:
                parser.error("La sortie existe déjà (utiliser --force)")
    return args


def colorize(depth, gradient):
    gray = cv2.normalize(depth, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
    if gradient == "bw":
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    if gradient == "lime":
        # Interpolation en BGR du vert forêt au jaune citron.
        ramp = np.linspace([35, 55, 0], [45, 245, 255], 256).astype(np.uint8)
        return ramp[gray]
    return cv2.applyColorMap(gray, PALETTES[gradient])


def load_estimator(gradient):
    import torch
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation

    device = "cpu"
    if torch.cuda.is_available():
        device = "cuda"
    elif torch.backends.mps.is_available():
        device = "mps"
    processor = AutoImageProcessor.from_pretrained(MODEL)
    model = AutoModelForDepthEstimation.from_pretrained(MODEL).to(device).eval()

    @torch.inference_mode()
    def estimate(frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        inputs = processor(images=rgb, return_tensors="pt").to(device)
        depth = model(**inputs).predicted_depth
        resized = torch.nn.functional.interpolate(
            depth[:, None], size=frame.shape[:2], mode="bicubic", align_corners=False
        )
        return colorize(resized[0, 0].cpu().numpy(), gradient)

    return estimate


def frames(args, capture):
    if args.mode == "image":
        image = cv2.imread(args.input)
        if image is None:
            raise ValueError("Image illisible")
        yield image
        return

    source = int(args.input) if args.input.isdecimal() else args.input
    if not capture.open(source):
        raise ValueError("Impossible d'ouvrir la vidéo")
    ok, frame = capture.read()
    if not ok:
        raise ValueError("Flux vidéo vide ou illisible")
    while ok:
        yield frame
        ok, frame = capture.read()


def run(args):
    capture = cv2.VideoCapture()
    writer = cv2.VideoWriter()
    estimate = None
    original = False
    try:
        for frame in frames(args, capture):
            if estimate is None:
                estimate = load_estimator(args.gradient)
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
            if args.mirror:
                frame = cv2.flip(frame, 1)
            result = estimate(frame)
            if args.output and args.mode == "image":
                if not cv2.imwrite(str(args.output), result):
                    raise OSError("Écriture de l'image impossible")
            elif args.output:
                if not writer.isOpened():
                    fps = args.fps or capture.get(cv2.CAP_PROP_FPS)
                    if not np.isfinite(fps) or fps <= 0:
                        fps = 30
                    codec = cv2.VideoWriter_fourcc(*"mp4v")
                    if not writer.open(str(args.output), codec, fps, frame.shape[1::-1]):
                        raise OSError("Écriture du MP4 impossible")
                writer.write(result)
            if args.preview:
                while True:
                    cv2.imshow(WINDOW, frame if original else result)
                    key = cv2.waitKey(0 if args.mode == "image" else 1)
                    if key in (27, ord("q")):
                        return
                    if key == 9:
                        original = not original
                    if args.mode == "video" or key != 9:
                        break
    finally:
        capture.release()
        writer.release()
        if args.preview:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        run(arguments())
    except (OSError, ValueError, RuntimeError, ImportError, cv2.error) as error:
        raise SystemExit(f"Erreur : {error}") from None
