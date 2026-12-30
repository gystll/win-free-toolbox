"""本地离线图片小助手模块（格式转换、体积压缩）。"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable

from PIL import Image, ImageOps, UnidentifiedImageError

from core.win_tools import ToolboxError, make_unique_path

IMAGE_FILE_TYPES = [
    ("常见图片格式", "*.webp *.png *.bmp *.jpg *.jpeg *.tif *.tiff *.gif"),
    ("WebP 图片", "*.webp"),
    ("PNG 图片", "*.png"),
    ("BMP 位图", "*.bmp"),
    ("JPG 图片", "*.jpg *.jpeg"),
]


def _prepare_rgb_for_jpeg(img: Image.Image) -> Image.Image:
    """将含透明通道或调色板的图片安全转换为带白底的 RGB。"""
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(white_bg, rgba).convert("RGB")
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def convert_images_format(
    image_paths: Iterable[str | Path],
    target_format: str = "JPG",
    quality: int = 92,
    output_dir: str | Path | None = None,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[list[Path], Path]:
    """
    批量将 WebP/PNG/BMP 等图片转换为通用 JPG 或 PNG。
    返回 (生成文件路径列表, 输出文件夹路径)。
    """
    paths = [Path(p) for p in image_paths if p]
    if not paths:
        raise ToolboxError("请先选择要转换格式的图片。")

    fmt_upper = target_format.strip().upper()
    if fmt_upper in ("JPG", "JPEG"):
        ext = ".jpg"
        pil_fmt = "JPEG"
    elif fmt_upper == "PNG":
        ext = ".png"
        pil_fmt = "PNG"
    else:
        raise ToolboxError(f"暂不支持转换到格式：{target_format}")

    out_folder = Path(output_dir) if output_dir else (paths[0].parent / f"格式转换_{fmt_upper}")
    try:
        out_folder.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise ToolboxError(f"没有权限创建输出文件夹：{out_folder}") from exc

    results: list[Path] = []
    total = len(paths)
    for idx, src in enumerate(paths, start=1):
        if not src.exists():
            raise ToolboxError(f"找不到图片文件：{src}")
        if progress_cb:
            progress_cb(f"正在转换第 {idx}/{total} 张：{src.name}")

        dest = make_unique_path(out_folder / f"{src.stem}{ext}")
        try:
            with Image.open(src) as img:
                img.load()
                if pil_fmt == "JPEG":
                    out_img = _prepare_rgb_for_jpeg(img)
                    out_img.save(dest, format="JPEG", quality=quality, optimize=True)
                else:
                    out_img = ImageOps.exif_transpose(img)
                    if out_img.mode not in ("RGB", "RGBA", "L", "LA"):
                        out_img = out_img.convert("RGBA")
                    out_img.save(dest, format="PNG", optimize=True)
            results.append(dest)
        except UnidentifiedImageError as exc:
            raise ToolboxError(f"图片「{src.name}」无法识别或已损坏。") from exc
        except PermissionError as exc:
            raise ToolboxError(f"没有权限保存文件：{dest}") from exc
        except Exception as exc:
            raise ToolboxError(f"转换图片「{src.name}」失败：{exc}") from exc

    return results, out_folder


def compress_images(
    image_paths: Iterable[str | Path],
    quality: int = 75,
    max_dimension: int | None = None,
    convert_to_jpg: bool = True,
    output_dir: str | Path | None = None,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[list[Path], Path, int, int]:
    """
    批量压缩图片体积，方便微信/网页上传。
    返回 (生成文件列表, 输出文件夹, 压缩前总字节数, 压缩后总字节数)。
    """
    paths = [Path(p) for p in image_paths if p]
    if not paths:
        raise ToolboxError("请先选择要压缩的图片。")

    out_folder = Path(output_dir) if output_dir else (paths[0].parent / "压缩后图片")
    try:
        out_folder.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise ToolboxError(f"没有权限创建输出文件夹：{out_folder}") from exc

    results: list[Path] = []
    before_bytes = 0
    after_bytes = 0
    total = len(paths)

    for idx, src in enumerate(paths, start=1):
        if not src.exists():
            raise ToolboxError(f"找不到图片文件：{src}")
        before_bytes += src.stat().st_size
        if progress_cb:
            progress_cb(f"正在压缩第 {idx}/{total} 张：{src.name}")

        try:
            with Image.open(src) as raw:
                raw.load()
                img = ImageOps.exif_transpose(raw)

                if max_dimension and max_dimension > 0:
                    w, h = img.size
                    longest = max(w, h)
                    if longest > max_dimension:
                        scale = max_dimension / float(longest)
                        new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                        img = img.resize(new_size, Image.Resampling.LANCZOS)

                src_ext = src.suffix.lower()
                use_jpg = convert_to_jpg or src_ext in (".jpg", ".jpeg", ".bmp", ".webp")
                if use_jpg:
                    dest = make_unique_path(out_folder / f"{src.stem}_压缩.jpg")
                    out_img = _prepare_rgb_for_jpeg(img)
                    out_img.save(dest, format="JPEG", quality=quality, optimize=True)
                else:
                    dest = make_unique_path(out_folder / f"{src.stem}_压缩.png")
                    if img.mode not in ("RGB", "RGBA", "L", "LA", "P"):
                        img = img.convert("RGBA")
                    img.save(dest, format="PNG", optimize=True, compress_level=9)

            after_bytes += dest.stat().st_size
            results.append(dest)
        except UnidentifiedImageError as exc:
            raise ToolboxError(f"图片「{src.name}」无法识别或已损坏。") from exc
        except PermissionError as exc:
            raise ToolboxError(f"没有权限保存文件：{out_folder}") from exc
        except Exception as exc:
            raise ToolboxError(f"压缩图片「{src.name}」失败：{exc}") from exc

    return results, out_folder, before_bytes, after_bytes
