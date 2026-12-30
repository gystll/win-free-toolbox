"""本地离线 PDF 工具箱模块（图片转 PDF、合并 PDF、拆分 PDF）。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Iterable

from PIL import Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

from core.win_tools import ToolboxError, make_unique_path

IMAGE_TO_PDF_TYPES = [
    ("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
    ("PNG 图片", "*.png"),
    ("JPG 图片", "*.jpg *.jpeg"),
    ("WebP 图片", "*.webp"),
]

PDF_FILE_TYPES = [("PDF 文档", "*.pdf")]


def _image_to_rgb_for_pdf(img: Image.Image) -> Image.Image:
    """修正手机拍照 EXIF 旋转，并将透明通道(RGBA/P/LA)铺上纯白底色转成 RGB。"""
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        composited = Image.alpha_composite(background, rgba)
        return composited.convert("RGB")
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def images_to_pdf(
    image_paths: Iterable[str | Path],
    output_pdf: str | Path,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[Path, int]:
    """
    将多张图片按顺序合成为一个高清 PDF。
    返回 (输出 PDF 路径, 页数)。
    """
    paths = [Path(p) for p in image_paths if p]
    if not paths:
        raise ToolboxError("请先添加至少一张图片。")

    target = Path(output_pdf)
    if target.suffix.lower() != ".pdf":
        target = target.with_suffix(".pdf")
    target = make_unique_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)

    rgb_images: list[Image.Image] = []
    try:
        total = len(paths)
        for idx, img_path in enumerate(paths, start=1):
            if not img_path.exists():
                raise ToolboxError(f"找不到图片文件：{img_path}")
            if progress_cb:
                progress_cb(f"正在处理第 {idx}/{total} 张图片：{img_path.name}")
            try:
                with Image.open(img_path) as raw_img:
                    raw_img.load()
                    rgb_images.append(_image_to_rgb_for_pdf(raw_img))
            except UnidentifiedImageError as exc:
                raise ToolboxError(f"无法识别图片文件（可能已损坏）：{img_path.name}") from exc

        first_img, rest_imgs = rgb_images[0], rgb_images[1:]
        if progress_cb:
            progress_cb("正在生成 PDF 文档，请稍候...")
        first_img.save(
            target,
            format="PDF",
            resolution=150.0,
            save_all=True,
            append_images=rest_imgs,
        )
    except PermissionError as exc:
        raise ToolboxError(f"没有权限写入文件：{target}\n如果该 PDF 正被打开，请先关闭后再试。") from exc
    except ToolboxError:
        raise
    except Exception as exc:
        raise ToolboxError(f"图片转 PDF 失败：{exc}") from exc
    finally:
        for im in rgb_images:
            try:
                im.close()
            except Exception:
                pass

    return target, len(paths)


def merge_pdfs(
    pdf_paths: Iterable[str | Path],
    output_pdf: str | Path,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[Path, int]:
    """
    按顺序合并多个 PDF 文件，返回 (输出 PDF 路径, 总页数)。
    """
    paths = [Path(p) for p in pdf_paths if p]
    if len(paths) < 2:
        raise ToolboxError("请至少选择 2 个 PDF 文件进行合并。")

    target = Path(output_pdf)
    if target.suffix.lower() != ".pdf":
        target = target.with_suffix(".pdf")
    target = make_unique_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()
    total_pages = 0
    try:
        total_files = len(paths)
        for idx, pdf_path in enumerate(paths, start=1):
            if not pdf_path.exists():
                raise ToolboxError(f"找不到 PDF 文件：{pdf_path}")
            if progress_cb:
                progress_cb(f"正在读取第 {idx}/{total_files} 个 PDF：{pdf_path.name}")
            try:
                reader = PdfReader(str(pdf_path))
                if reader.is_encrypted:
                    raise ToolboxError(
                        f"文件「{pdf_path.name}」已加密保护，无法直接合并。\n请先解除密码保护后再试。"
                    )
                for page in reader.pages:
                    writer.add_page(page)
                    total_pages += 1
            except PdfReadError as exc:
                raise ToolboxError(f"PDF 文件「{pdf_path.name}」已损坏或格式无效，无法读取。") from exc

        if total_pages == 0:
            raise ToolboxError("选中的 PDF 没有任何页面。")

        if progress_cb:
            progress_cb("正在保存合并后的 PDF...")
        with open(target, "wb") as f:
            writer.write(f)
    except PermissionError as exc:
        raise ToolboxError(f"没有权限写入文件：{target}") from exc
    except ToolboxError:
        raise
    except Exception as exc:
        raise ToolboxError(f"合并 PDF 失败：{exc}") from exc
    finally:
        writer.close()

    return target, total_pages


def get_pdf_page_count(pdf_path: str | Path) -> int:
    """获取 PDF 总页数，失败时抛出友好中文异常。"""
    path = Path(pdf_path)
    if not path.exists():
        raise ToolboxError(f"找不到 PDF 文件：{path}")
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ToolboxError(f"文件「{path.name}」已加密，暂不支持拆分带密码的 PDF。")
        return len(reader.pages)
    except PdfReadError as exc:
        raise ToolboxError(f"无法读取 PDF 文件「{path.name}」，文件可能已损坏。") from exc
    except ToolboxError:
        raise
    except Exception as exc:
        raise ToolboxError(f"读取 PDF 页数失败：{exc}") from exc


def parse_page_ranges(range_str: str, max_pages: int) -> list[int]:
    """
    解析页码范围字符串（例如 '1-3, 5, 8-10'，支持中文逗号）为 0-based 页码索引列表。
    """
    cleaned = (range_str or "").strip().replace("，", ",").replace("－", "-").replace("—", "-")
    if not cleaned:
        raise ToolboxError("请输入要提取的页码范围，例如：1-3, 5")

    tokens = [t.strip() for t in cleaned.split(",") if t.strip()]
    if not tokens:
        raise ToolboxError("页码格式不正确，请输入类似 1-3, 5 的格式。")

    indices: list[int] = []
    for token in tokens:
        if re.fullmatch(r"\d+", token):
            page_num = int(token)
            if page_num < 1 or page_num > max_pages:
                raise ToolboxError(f"页码 {page_num} 超出范围（该 PDF 共 {max_pages} 页）。")
            indices.append(page_num - 1)
        elif m := re.fullmatch(r"(\d+)\s*-\s*(\d+)", token):
            start_p, end_p = int(m.group(1)), int(m.group(2))
            if start_p < 1 or end_p > max_pages:
                raise ToolboxError(f"页码范围 {start_p}-{end_p} 超出范围（该 PDF 共 {max_pages} 页）。")
            if start_p > end_p:
                raise ToolboxError(f"页码范围 {start_p}-{end_p} 无效：起始页不能大于结束页。")
            indices.extend(range(start_p - 1, end_p))
        else:
            raise ToolboxError(
                f"无法识别的页码写法「{token}」。\n正确示例：1-3, 5, 8-10"
            )

    return indices


def split_pdf(
    pdf_path: str | Path,
    range_str: str,
    output_pdf: str | Path,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[Path, int]:
    """
    按页码范围提取 PDF 页面生成新文件，返回 (输出 PDF 路径, 提取页数)。
    """
    src = Path(pdf_path)
    if not src.exists():
        raise ToolboxError(f"找不到 PDF 文件：{src}")

    target = Path(output_pdf)
    if target.suffix.lower() != ".pdf":
        target = target.with_suffix(".pdf")
    target = make_unique_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()
    try:
        reader = PdfReader(str(src))
        if reader.is_encrypted:
            raise ToolboxError(f"文件「{src.name}」已加密，无法拆分。")
        total_pages = len(reader.pages)
        selected_indices = parse_page_ranges(range_str, total_pages)

        if progress_cb:
            progress_cb(f"正在提取 {len(selected_indices)} 页...")
        for idx in selected_indices:
            writer.add_page(reader.pages[idx])

        with open(target, "wb") as f:
            writer.write(f)
    except PdfReadError as exc:
        raise ToolboxError(f"PDF 文件「{src.name}」已损坏，无法读取。") from exc
    except PermissionError as exc:
        raise ToolboxError(f"没有权限写入文件：{target}") from exc
    except ToolboxError:
        raise
    except Exception as exc:
        raise ToolboxError(f"拆分 PDF 失败：{exc}") from exc
    finally:
        writer.close()

    return target, len(selected_indices)
