# -*- coding: utf-8 -*-
"""
PDF图像提取模块

提供从PDF文件中提取图像的功能。
"""

import contextlib
import tempfile
from pathlib import Path
from typing import List, Tuple, Generator, Optional
import logging

import fitz

logger = logging.getLogger(__name__)


@contextlib.contextmanager
def extract_images_from_pdf(pdf_path: str) -> Generator[Tuple[List[Path], Optional[Path]], None, None]:
    """
    从PDF提取图像到临时目录的上下文管理器

    业务目标: 将PDF转换为图像序列，为IIIF瓦片生成做准备
    技术选择: 使用上下文管理器确保资源正确清理
    错误处理: 捕获提取过程中的异常，确保流程稳定

    Args:
        pdf_path: PDF文件路径

    Yields:
        (图像路径列表, 临时目录路径)

    Example:
        >>> with extract_images_from_pdf("test.pdf") as (images, temp_dir):
        ...     for img in images:
        ...         print(img)
    """
    doc = None
    temp_dir = None

    try:
        # 打开PDF文档
        doc = fitz.open(pdf_path)
        image_count = 0

        # 创建临时目录存储提取的图像
        temp_dir = Path(tempfile.mkdtemp(prefix="pdf2iiif_"))
        logger.info(f"使用临时目录: {temp_dir}")

        images = []
        for i in range(len(doc)):
            page = i + 1
            logger.info(f"从第 {page} 页提取图像...")

            for img in doc.get_page_images(i):
                xref = img[0]
                image_data = doc.extract_image(xref)
                pix = None
                try:
                    pix = fitz.Pixmap(image_data["image"])
                    target_out = temp_dir / f"{image_count:02}.jpg"

                    if pix.n - pix.alpha < 4:  # GRAY or RGB
                        pix.save(target_out)
                    else:  # CMYK: convert to RGB first
                        pix_rgb = fitz.Pixmap(fitz.csRGB, pix)
                        try:
                            pix_rgb.save(target_out)
                        finally:
                            if pix_rgb is not None:
                                pix_rgb = None

                    # 验证图像是否成功保存
                    if target_out.exists() and target_out.stat().st_size > 0:
                        images.append(target_out)
                    else:
                        logger.warning(f"图像 {image_count:02} 保存失败")

                finally:
                    if pix is not None:
                        pix = None

                image_count += 1

        logger.info(f"提取完成，共 {image_count} 个图像")
        yield images, temp_dir

    except Exception as e:
        logger.error(f"提取图像时发生错误: {e}")
        # 清理临时目录
        if temp_dir and temp_dir.exists():
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    finally:
        # 确保关闭PDF文档
        if doc is not None:
            doc.close()


class PDFExtractor:
    """PDF图像提取器

    业务目标: 提供更灵活的PDF图像提取接口
    设计原则: 支持多种提取策略，便于扩展
    """

    def __init__(self):
        """初始化PDF提取器"""
        self.logger = logging.getLogger(f"{__name__}.PDFExtractor")

    def extract(
        self,
        pdf_path: str,
        output_dir: Optional[Path] = None,
        image_format: str = "jpg"
    ) -> List[Path]:
        """
        提取PDF中的图像

        Args:
            pdf_path: PDF文件路径
            output_dir: 输出目录，如果为None则使用临时目录
            image_format: 图像格式 (jpg, png)

        Returns:
            提取的图像路径列表

        Raises:
            Exception: 提取失败时抛出
        """
        use_temp = output_dir is None

        if output_dir is None:
            context = extract_images_from_pdf(pdf_path)
        else:
            context = self._extract_to_dir(pdf_path, output_dir, image_format)

        with context as (images, _):
            if use_temp:
                # 复制临时图像到输出目录
                result = []
                for img in images:
                    target = output_dir / img.name
                    import shutil
                    shutil.copy2(img, target)
                    result.append(target)
                return result
            else:
                return images

    @contextlib.contextmanager
    def _extract_to_dir(
        self,
        pdf_path: str,
        output_dir: Path,
        image_format: str
    ):
        """提取图像到指定目录"""
        doc = None
        try:
            doc = fitz.open(pdf_path)
            image_count = 0

            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)

            images = []
            for i in range(len(doc)):
                for img in doc.get_page_images(i):
                    xref = img[0]
                    image_data = doc.extract_image(xref)
                    pix = fitz.Pixmap(image_data["image"])

                    try:
                        target_out = output_dir / f"{image_count:02}.{image_format}"

                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            pix.save(target_out)
                        else:  # CMYK: convert to RGB first
                            pix_rgb = fitz.Pixmap(fitz.csRGB, pix)
                            try:
                                pix_rgb.save(target_out)
                            finally:
                                pix_rgb = None

                        if target_out.exists() and target_out.stat().st_size > 0:
                            images.append(target_out)

                    finally:
                        pix = None

                    image_count += 1

            yield images, output_dir

        finally:
            if doc is not None:
                doc.close()

    def get_page_count(self, pdf_path: str) -> int:
        """
        获取PDF页数

        Args:
            pdf_path: PDF文件路径

        Returns:
            页数
        """
        doc = None
        try:
            doc = fitz.open(pdf_path)
            return len(doc)
        finally:
            if doc is not None:
                doc.close()
