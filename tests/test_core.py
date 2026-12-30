"""核心模块与界面启动自动化测试。"""

from __future__ import annotations

import shutil
import struct
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

import py7zr
from PIL import Image
from pypdf import PdfReader

from core.archive_tools import create_zip_archive, decode_zip_filename, extract_archive
from core.image_tools import compress_images, convert_images_format
from core.pdf_tools import get_pdf_page_count, images_to_pdf, merge_pdfs, parse_page_ranges, split_pdf
from core.win_tools import ToolboxError


class TestCoreModules(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="win_toolbox_test_"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_zip_gbk_chinese_filename_extract_and_create(self) -> None:
        # 构造不含 UTF-8 标志位(0x800)的 GBK 文件名 ZIP（模拟老式 Windows 压缩工具）
        gbk_zip = self.tmp / "测试资料.zip"
        zh_name = "中文目录/财务报表_2026.txt"
        raw_gbk = zh_name.encode("gbk")
        # 先用标准 zipfile 写一个占位条目，再替换为原始 GBK 字节测试 decode_zip_filename + extract_archive
        with zipfile.ZipFile(gbk_zip, "w") as zf:
            zf.writestr("placeholder", "你好世界".encode("utf-8"))

        # 直接修补 zip 中文件名为 GBK 并清除 0x800 bit
        data = bytearray(gbk_zip.read_bytes())
        ph = b"placeholder"
        assert len(raw_gbk) != len(ph)
        # 用等长 GBK 文件名构造测试
        equal_zh = "中文文件.txt"  # 4*2 + 4 = 12 bytes
        raw_equal = equal_zh.encode("gbk")
        assert len(raw_equal) == 12
        ph12 = b"abcdefghijkl"
        with zipfile.ZipFile(gbk_zip, "w") as zf:
            zf.writestr(ph12.decode("ascii"), "测试内容123".encode("utf-8"))
        raw = bytearray(gbk_zip.read_bytes())
        # 清除两个 header 中的 UTF-8 bit (bit 11 -> 0x0800)
        # Local file header flag at offset 6..8
        flags_lh = struct.unpack_from("<H", raw, 6)[0] & ~0x0800
        struct.pack_into("<H", raw, 6, flags_lh)
        cd_pos = raw.index(b"PK\x01\x02")
        flags_cd = struct.unpack_from("<H", raw, cd_pos + 8)[0] & ~0x0800
        struct.pack_into("<H", raw, cd_pos + 8, flags_cd)
        raw = raw.replace(ph12, raw_equal)
        gbk_zip.write_bytes(bytes(raw))

        with zipfile.ZipFile(gbk_zip, "r") as zf:
            info = zf.infolist()[0]
            self.assertEqual(decode_zip_filename(info), equal_zh)

        dest_dir, count = extract_archive(gbk_zip)
        self.assertEqual(count, 1)
        extracted_file = dest_dir / equal_zh
        self.assertTrue(extracted_file.exists())
        self.assertEqual(extracted_file.read_text(encoding="utf-8"), "测试内容123")

        # 测试打包文件夹为 ZIP
        packed_zip, packed_count = create_zip_archive([dest_dir])
        self.assertEqual(packed_count, 1)
        self.assertTrue(packed_zip.exists())

    def test_extract_7z_and_tar_gz_and_bad_archive(self) -> None:
        src_dir = self.tmp / "src"
        src_dir.mkdir()
        (src_dir / "笔记.txt").write_text("hello 7z", encoding="utf-8")

        seven_z = self.tmp / "文档包.7z"
        with py7zr.SevenZipFile(seven_z, "w") as sz:
            sz.write(src_dir / "笔记.txt", arcname="笔记.txt")
        dest_7z, cnt_7z = extract_archive(seven_z)
        self.assertEqual(cnt_7z, 1)
        self.assertTrue((dest_7z / "笔记.txt").exists())

        tgz = self.tmp / "归档.tar.gz"
        with tarfile.open(tgz, "w:gz") as tf:
            tf.add(src_dir / "笔记.txt", arcname="笔记.txt")
        dest_tgz, cnt_tgz = extract_archive(tgz)
        self.assertEqual(cnt_tgz, 1)
        self.assertEqual(dest_tgz.name, "归档")
        self.assertTrue((dest_tgz / "笔记.txt").exists())

        corrupt = self.tmp / "损坏.zip"
        corrupt.write_bytes(b"not a zip file")
        with self.assertRaises(ToolboxError):
            extract_archive(corrupt)

    def test_pdf_images_merge_split(self) -> None:
        img1 = self.tmp / "图1_透明.png"
        img2 = self.tmp / "图2.webp"
        Image.new("RGBA", (400, 300), (255, 0, 0, 128)).save(img1, format="PNG")
        Image.new("RGB", (300, 400), (0, 128, 255)).save(img2, format="WEBP")

        pdf1 = self.tmp / "合成1.pdf"
        out1, p1 = images_to_pdf([img1, img2], pdf1)
        self.assertEqual(p1, 2)
        self.assertEqual(get_pdf_page_count(out1), 2)

        pdf2 = self.tmp / "合成2.pdf"
        out2, p2 = images_to_pdf([img1], pdf2)
        self.assertEqual(p2, 1)

        merged = self.tmp / "总合并.pdf"
        merged_out, total = merge_pdfs([out1, out2], merged)
        self.assertEqual(total, 3)
        self.assertEqual(len(PdfReader(str(merged_out)).pages), 3)

        split_out = self.tmp / "提取.pdf"
        split_res, ext_cnt = split_pdf(merged_out, "1-2，3", split_out)
        self.assertEqual(ext_cnt, 3)
        self.assertEqual(get_pdf_page_count(split_res), 3)

        self.assertEqual(parse_page_ranges("1-2, 3", 3), [0, 1, 2])
        with self.assertRaises(ToolboxError):
            parse_page_ranges("1-5", 3)
        with self.assertRaises(ToolboxError):
            parse_page_ranges("3-1", 3)

    def test_image_convert_and_compress(self) -> None:
        webp_path = self.tmp / "网图.webp"
        png_rgba = self.tmp / "透明图.png"
        Image.new("RGB", (2400, 1600), (40, 120, 220)).save(webp_path, format="WEBP")
        Image.new("RGBA", (800, 600), (200, 50, 50, 100)).save(png_rgba, format="PNG")

        converted, out_dir = convert_images_format([webp_path, png_rgba], target_format="JPG")
        self.assertEqual(len(converted), 2)
        self.assertTrue(all(p.suffix == ".jpg" and p.exists() for p in converted))
        self.assertTrue(out_dir.exists())

        compressed, comp_dir, before_b, after_b = compress_images(
            [webp_path, png_rgba], quality=60, max_dimension=1280
        )
        self.assertEqual(len(compressed), 2)
        self.assertGreater(before_b, 0)
        self.assertGreater(after_b, 0)
        with Image.open(compressed[0]) as im:
            self.assertLessEqual(max(im.size), 1280)
        self.assertTrue(comp_dir.exists())


if __name__ == "__main__":
    unittest.main()
