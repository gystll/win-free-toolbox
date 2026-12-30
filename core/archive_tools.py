"""本地离线压缩与解压模块（支持 ZIP 中文防乱码、7Z、TAR 等格式）。"""

from __future__ import annotations

import os
import shutil
import tarfile
import zipfile
from pathlib import Path
from typing import Callable, Iterable

import py7zr
from py7zr.exceptions import Bad7zFile, PasswordRequired

from core.win_tools import ToolboxError, get_desktop_dir, make_unique_path

ARCHIVE_FILE_TYPES = [
    ("所有支持的压缩包", "*.zip *.7z *.tar *.tar.gz *.tgz *.tar.bz2 *.tbz2 *.tar.xz *.txz"),
    ("ZIP 压缩包", "*.zip"),
    ("7Z 压缩包", "*.7z"),
    ("TAR 压缩包", "*.tar *.tar.gz *.tgz *.tar.bz2 *.tbz2 *.tar.xz *.txz"),
]

_TAR_SUFFIXES = (".tar.gz", ".tar.bz2", ".tar.xz", ".tgz", ".tbz2", ".txz", ".tar")


def decode_zip_filename(info: zipfile.ZipInfo) -> str:
    """修复 Windows/国内压缩软件生成的 ZIP 中文文件名 CP437 乱码问题。"""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        raw_bytes = info.filename.encode("cp437")
    except UnicodeEncodeError:
        return info.filename

    for encoding in ("utf-8", "gb18030", "big5", "shift_jis"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("gb18030", errors="replace")


def _safe_target_path(base_dir: Path, member_name: str) -> Path:
    """防止压缩包路径穿越攻击（ZipSlip），确保所有解压文件落在目标目录内。"""
    # 统一分隔符并去除前导斜杠和盘符前缀
    normalized = member_name.replace("\\", "/").lstrip("/")
    if ":" in normalized.split("/")[0]:
        normalized = normalized.split(":", 1)[-1].lstrip("/")
    parts = [p for p in normalized.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise ToolboxError(f"压缩包包含不安全的路径（{member_name}），已阻止解压以保护系统安全。")

    base_resolved = base_dir.resolve()
    target = (base_resolved / Path(*parts)) if parts else base_resolved
    target_resolved = target.resolve()
    if target_resolved != base_resolved and base_resolved not in target_resolved.parents:
        raise ToolboxError(f"压缩包路径越界（{member_name}），已阻止解压。")
    return target_resolved


def get_archive_stem(archive_path: Path) -> str:
    """获取压缩包去掉扩展名后的名称（支持 .tar.gz 等复合后缀）。"""
    lower_name = archive_path.name.lower()
    for suffix in _TAR_SUFFIXES:
        if lower_name.endswith(suffix):
            return archive_path.name[: -len(suffix)] or archive_path.stem
    return archive_path.stem or "解压文件"


def get_extract_destination(archive_path: Path) -> Path:
    """在压缩包同级目录生成同名目标文件夹路径。"""
    stem = get_archive_stem(archive_path)
    candidate = archive_path.parent / stem
    if candidate.exists() and candidate.is_file():
        candidate = archive_path.parent / f"{stem}_解压"
    if candidate.exists() and any(candidate.iterdir()):
        # 同名文件夹非空时，自动创建不冲突的新文件夹避免覆盖原有文件
        candidate = make_unique_path(candidate)
    return candidate


def _extract_zip(archive_path: Path, dest_dir: Path, progress_cb: Callable[[str], None] | None) -> int:
    count = 0
    try:
        with zipfile.ZipFile(archive_path, "r") as zf:
            infos = zf.infolist()
            for info in infos:
                if info.flag_bits & 0x1:
                    raise ToolboxError("这个 ZIP 压缩包设有密码，目前暂不支持自动解密密码压缩包。")
                decoded_name = decode_zip_filename(info)
                if not decoded_name or decoded_name.endswith("/"):
                    dir_path = _safe_target_path(dest_dir, decoded_name)
                    dir_path.mkdir(parents=True, exist_ok=True)
                    continue

                target_path = _safe_target_path(dest_dir, decoded_name)
                target_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                count += 1
                if progress_cb and count % 10 == 0:
                    progress_cb(f"已解压 {count} 个文件...")
    except zipfile.BadZipFile as exc:
        raise ToolboxError("压缩包文件可能已损坏或不是标准 ZIP 文件，无法解压。") from exc
    except RuntimeError as exc:
        msg = str(exc).lower()
        if "encrypted" in msg or "password" in msg:
            raise ToolboxError("这个 ZIP 压缩包已加密，暂不支持带密码解压。") from exc
        raise ToolboxError(f"解压 ZIP 失败：{exc}") from exc
    return count


def _extract_7z(archive_path: Path, dest_dir: Path) -> int:
    try:
        with py7zr.SevenZipFile(archive_path, mode="r") as sz:
            if getattr(sz, "needs_password", lambda: False)():
                raise ToolboxError("这个 7z 压缩包设有密码，暂不支持带密码解压。")
            names = sz.getnames()
            for name in names:
                _safe_target_path(dest_dir, name)
            sz.extractall(path=dest_dir)
            return sum(1 for p in dest_dir.rglob("*") if p.is_file())
    except PasswordRequired as exc:
        raise ToolboxError("这个 7z 压缩包设有密码，暂不支持带密码解压。") from exc
    except Bad7zFile as exc:
        raise ToolboxError("7z 压缩包可能已损坏或格式无效，无法解压。") from exc
    except ToolboxError:
        raise
    except Exception as exc:
        raise ToolboxError(f"解压 7z 文件失败：{exc}") from exc


def _extract_tar(archive_path: Path, dest_dir: Path, progress_cb: Callable[[str], None] | None) -> int:
    count = 0
    try:
        with tarfile.open(archive_path, mode="r:*") as tf:
            members = tf.getmembers()
            for member in members:
                if member.issym() or member.islnk():
                    # 跳过不安全的符号链接/硬链接
                    continue
                target_path = _safe_target_path(dest_dir, member.name)
                if member.isdir():
                    target_path.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    src = tf.extractfile(member)
                    if src is not None:
                        with src, open(target_path, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        count += 1
                        if progress_cb and count % 10 == 0:
                            progress_cb(f"已解压 {count} 个文件...")
    except (tarfile.TarError, EOFError) as exc:
        raise ToolboxError("TAR 压缩包可能已损坏或格式不支持，无法解压。") from exc
    return count


def extract_archive(
    archive_path: str | Path,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[Path, int]:
    """
    一键解压压缩包到同级同名文件夹。
    返回 (目标文件夹路径, 解压文件数)。
    """
    src = Path(archive_path)
    if not src.exists() or not src.is_file():
        raise ToolboxError(f"找不到压缩包文件：{src}")

    lower_name = src.name.lower()
    dest_dir = get_extract_destination(src)
    created_new = not dest_dir.exists()

    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        if lower_name.endswith(".zip"):
            file_count = _extract_zip(src, dest_dir, progress_cb)
        elif lower_name.endswith(".7z"):
            if progress_cb:
                progress_cb("正在解压 7z 文件，请稍候...")
            file_count = _extract_7z(src, dest_dir)
        elif any(lower_name.endswith(s) for s in _TAR_SUFFIXES):
            file_count = _extract_tar(src, dest_dir, progress_cb)
        else:
            raise ToolboxError(
                f"暂不支持该格式（{src.suffix or '未知'}）。\n目前支持：.zip、.7z、.tar、.tar.gz、.tgz、.tar.bz2、.tar.xz"
            )
    except PermissionError as exc:
        raise ToolboxError(f"没有权限写入目标文件夹：{dest_dir}\n请尝试把压缩包移动到桌面后再解压。") from exc
    except ToolboxError:
        if created_new and dest_dir.exists() and not any(dest_dir.iterdir()):
            shutil.rmtree(dest_dir, ignore_errors=True)
        raise
    except Exception as exc:
        if created_new and dest_dir.exists() and not any(dest_dir.iterdir()):
            shutil.rmtree(dest_dir, ignore_errors=True)
        raise ToolboxError(f"解压过程发生异常：{exc}") from exc

    return dest_dir, file_count


def create_zip_archive(
    sources: Iterable[str | Path],
    output_zip: str | Path | None = None,
    save_to_desktop: bool = False,
    progress_cb: Callable[[str], None] | None = None,
) -> tuple[Path, int]:
    """
    将选中的单个文件夹或多个文件打包为标准 UTF-8 .zip 文件。
    返回 (生成zip路径, 打包文件数)。
    """
    src_paths = [Path(p) for p in sources if p]
    if not src_paths:
        raise ToolboxError("请先选择至少一个文件或文件夹再打包。")

    for p in src_paths:
        if not p.exists():
            raise ToolboxError(f"找不到要打包的路径：{p}")

    if output_zip is not None:
        target_zip = make_unique_path(Path(output_zip))
    else:
        first = src_paths[0]
        base_dir = get_desktop_dir() if save_to_desktop else first.parent
        if len(src_paths) == 1:
            base_name = first.name if first.is_dir() else first.stem
        else:
            base_name = f"{first.parent.name or '打包文件'}_等{len(src_paths)}项"
        target_zip = make_unique_path(base_dir / f"{base_name}.zip")

    target_zip.parent.mkdir(parents=True, exist_ok=True)
    target_resolved = target_zip.resolve()

    count = 0
    try:
        with zipfile.ZipFile(target_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for item in src_paths:
                item_resolved = item.resolve()
                if item.is_dir():
                    root_name = item.name
                    has_entries = False
                    for root, dirs, files in os.walk(item):
                        root_path = Path(root)
                        rel_dir = root_path.relative_to(item)
                        arc_dir = Path(root_name) / rel_dir if str(rel_dir) != "." else Path(root_name)
                        if not dirs and not files:
                            zf.writestr(arc_dir.as_posix().rstrip("/") + "/", b"")
                            has_entries = True
                        for fname in files:
                            fpath = root_path / fname
                            if fpath.resolve() == target_resolved:
                                continue
                            arcname = (arc_dir / fname).as_posix()
                            zf.write(fpath, arcname=arcname)
                            count += 1
                            has_entries = True
                            if progress_cb and count % 15 == 0:
                                progress_cb(f"已打包 {count} 个文件...")
                    if not has_entries:
                        zf.writestr(root_name + "/", b"")
                else:
                    if item_resolved == target_resolved:
                        continue
                    zf.write(item, arcname=item.name)
                    count += 1
                    if progress_cb and count % 15 == 0:
                        progress_cb(f"已打包 {count} 个文件...")
    except PermissionError as exc:
        if target_zip.exists():
            target_zip.unlink(missing_ok=True)
        raise ToolboxError(f"没有权限创建压缩包：{target_zip}") from exc
    except Exception as exc:
        if target_zip.exists():
            target_zip.unlink(missing_ok=True)
        raise ToolboxError(f"打包 ZIP 失败：{exc}") from exc

    return target_zip, count
