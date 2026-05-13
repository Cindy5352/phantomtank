from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageOps


np.seterr(divide="ignore", invalid="ignore")


@dataclass(frozen=True)
class GenerationConfig:
    size: tuple[int, int] | None = None
    fit: str = "cover"
    mobile_white_light: float = 1.20
    mobile_black_light: float = 0.12
    mobile_white_color: float = 0.56
    mobile_black_color: float = 0.60


def parse_size(value: str | None) -> tuple[int, int] | None:
    if value is None:
        return None
    text = value.lower().strip().replace(" ", "")
    for sep in ("x", ",", "*"):
        if sep in text:
            left, right = text.split(sep, 1)
            return int(left), int(right)
    raise ValueError(f"Invalid size value: {value!r}")


def load_image(path: str | Path) -> Image.Image:
    file_path = Path(path)
    if file_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Unsupported image type. Use PNG, JPG, or JPEG.")
    with Image.open(file_path) as img:
        return ImageOps.exif_transpose(img).convert("RGBA")


def fit_image(image: Image.Image, size: tuple[int, int], fit: str) -> Image.Image:
    if fit == "contain":
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        resized = ImageOps.contain(image, size, method=Image.Resampling.LANCZOS)
        offset = ((size[0] - resized.width) // 2, (size[1] - resized.height) // 2)
        canvas.alpha_composite(resized, offset)
        return canvas
    if fit != "cover":
        raise ValueError("fit must be 'cover' or 'contain'")
    return ImageOps.fit(image, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def _resize_image(im1: Image.Image, im2: Image.Image, mode: str) -> Tuple[Image.Image, Image.Image]:
    wimg = im1.convert(mode)
    bimg = im2.convert(mode)

    wwidth, wheight = wimg.size
    bwidth, bheight = bimg.size

    width = max(wwidth, bwidth)
    height = max(wheight, bheight)

    base = 255 if mode == "L" else (255, 255, 255)
    wbase = Image.new(mode, (width, height), base)
    bbase = Image.new(mode, (width, height), 0)

    wbase.paste(wimg, ((width - wwidth) // 2, (height - wheight) // 2))
    bbase.paste(bimg, ((width - bwidth) // 2, (height - bheight) // 2))
    return wbase, bbase


def _prepare_image(image: Image.Image) -> Image.Image:
    return ImageOps.autocontrast(image, cutoff=1)


def _apply_color_tuning(image: Image.Image, brightness: float, color: float) -> Image.Image:
    image = ImageEnhance.Brightness(image).enhance(brightness)
    if color != 1.0:
        gray = ImageOps.grayscale(image)
        rgb = image.convert("RGB")
        arr = np.array(rgb).astype("float64")
        g = np.array(gray).astype("float64") / 255.0
        arr *= color
        arr[:, :, 0] += g * (1.0 - color)
        arr[:, :, 1] += g * (1.0 - color)
        arr[:, :, 2] += g * (1.0 - color)
        arr[arr > 255] = 255
        image = Image.fromarray(arr.astype("uint8"), "RGB")
    return image


def _color_car(
    white_img: Image.Image,
    black_img: Image.Image,
    *,
    white_light: float,
    black_light: float,
    white_color: float,
    black_color: float,
) -> Image.Image:
    white_img = _prepare_image(white_img.convert("RGB"))
    black_img = _prepare_image(black_img.convert("RGB"))

    white_img = _apply_color_tuning(white_img, white_light, white_color)
    black_img = _apply_color_tuning(black_img, black_light, black_color)

    white_img, black_img = _resize_image(white_img, black_img, "RGB")

    wpix = np.array(white_img).astype("float64")
    bpix = np.array(black_img).astype("float64")

    wpix /= 255.0
    bpix /= 255.0

    wgray = wpix[:, :, 0] * 0.334 + wpix[:, :, 1] * 0.333 + wpix[:, :, 2] * 0.333
    wpix *= white_color
    wpix[:, :, 0] += wgray * (1.0 - white_color)
    wpix[:, :, 1] += wgray * (1.0 - white_color)
    wpix[:, :, 2] += wgray * (1.0 - white_color)

    bgray = bpix[:, :, 0] * 0.334 + bpix[:, :, 1] * 0.333 + bpix[:, :, 2] * 0.333
    bpix *= black_color
    bpix[:, :, 0] += bgray * (1.0 - black_color)
    bpix[:, :, 1] += bgray * (1.0 - black_color)
    bpix[:, :, 2] += bgray * (1.0 - black_color)

    d = 1.0 - wpix + bpix
    d[:, :, 0] = d[:, :, 1] = d[:, :, 2] = d[:, :, 0] * 0.222 + d[:, :, 1] * 0.707 + d[:, :, 2] * 0.071

    p = np.where(d != 0, bpix / d * 255.0, 255.0)
    a = d[:, :, 0] * 255.0

    colors = np.zeros((p.shape[0], p.shape[1], 4))
    colors[:, :, :3] = p
    colors[:, :, -1] = a
    colors[colors > 255] = 255

    return Image.fromarray(colors.astype("uint8")).convert("RGBA")


def build_variant(
    cover: Image.Image,
    hidden: Image.Image,
    *,
    config: GenerationConfig,
    white_light: float,
    black_light: float,
    white_color: float,
    black_color: float,
) -> Image.Image:
    if config.size is not None:
        cover = fit_image(cover, config.size, config.fit)
        hidden = fit_image(hidden, config.size, config.fit)
    elif cover.size != hidden.size:
        target = cover.size
        hidden = fit_image(hidden, target, config.fit)

    return _color_car(
        cover,
        hidden,
        white_light=white_light,
        black_light=black_light,
        white_color=white_color,
        black_color=black_color,
    )


def generate_mobile_output(
    cover_path: str | Path,
    hidden_path: str | Path,
    out_dir: str | Path,
    config: GenerationConfig,
) -> dict[str, Path]:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    cover = load_image(cover_path)
    hidden = load_image(hidden_path)

    mobile = build_variant(
        cover,
        hidden,
        config=config,
        white_light=config.mobile_white_light,
        black_light=config.mobile_black_light,
        white_color=config.mobile_white_color,
        black_color=config.mobile_black_color,
    )

    mobile_path = out_path / "output.png"
    mobile.save(mobile_path, format="PNG", optimize=True)

    return {"mobile": mobile_path}
