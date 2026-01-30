# -*- coding: utf-8 -*-
"""
图像处理模块

提供图像处理相关的工具函数。
"""

import shutil
from pathlib import Path
from typing import List, Tuple, Optional
import logging

from PIL import Image

logger = logging.getLogger(__name__)


class ImageProcessor:
    """图像处理器

    业务目标: 提供常见的图像处理操作
    设计原则: 简单高效，专注于IIIF相关需求
    """

    def __init__(self):
        """初始化图像处理器"""
        self.logger = logging.getLogger(f"{__name__}.ImageProcessor")

    def get_image_info(self, image_path: Path) -> Tuple[int, int]:
        """
        获取图像尺寸

        Args:
            image_path: 图像文件路径

        Returns:
            (宽度, 高度)

        Raises:
            Exception: 读取失败时抛出
        """
        with Image.open(image_path) as img:
            return img.width, img.height

    def copy_images(
        self,
        images: List[Path],
        target_dir: Path,
        preserve_names: bool = True
    ) -> List[Path]:
        """
        复制图像文件到目标目录

        业务背景: 批处理模式下需要将提取的图像复制到输出目录
        设计考虑: 支持批量复制，保留原始文件名

        Args:
            images: 源图像路径列表
            target_dir: 目标目录
            preserve_names: 是否保留原始文件名

        Returns:
            复制后的图像路径列表

        Raises:
            Exception: 复制失败时抛出
        """
        target_dir.mkdir(parents=True, exist_ok=True)
        copied = []

        for i, image_path in enumerate(images):
            if preserve_names:
                target_path = target_dir / image_path.name
            else:
                # 使用序号命名
                ext = image_path.suffix
                target_path = target_dir / f"{i:02}{ext}"

            try:
                shutil.copy2(image_path, target_path)

                # 验证复制是否成功
                if target_path.exists() and target_path.stat().st_size > 0:
                    copied.append(target_path)
                    self.logger.debug(f"复制成功: {image_path.name} -> {target_path}")
                else:
                    raise Exception(f"复制失败: 文件为空或不存在")

            except Exception as e:
                self.logger.error(f"复制图像失败 {image_path.name}: {e}")
                raise

        self.logger.info(f"复制完成，共 {len(copied)} 个图像文件")
        return copied

    def validate_images(self, images: List[Path]) -> List[Path]:
        """
        验证图像文件的有效性

        Args:
            images: 图像路径列表

        Returns:
            有效的图像路径列表
        """
        valid = []

        for img in images:
            try:
                # 尝试打开图像以验证其有效性
                with Image.open(img) as _:
                    if img.exists() and img.stat().st_size > 0:
                        valid.append(img)
                    else:
                        self.logger.warning(f"图像无效: {img}")
            except Exception as e:
                self.logger.warning(f"图像验证失败 {img}: {e}")

        return valid

    def get_total_size(self, images: List[Path]) -> int:
        """
        获取图像文件总大小

        Args:
            images: 图像路径列表

        Returns:
            总大小（字节）
        """
        return sum(img.stat().st_size for img in images if img.exists())

    def ensure_images_dir(self, base_dir: Path, subdir: Optional[str] = None) -> Path:
        """
        确保图像目录存在

        Args:
            base_dir: 基础目录
            subdir: 子目录名称（可选）

        Returns:
            图像目录路径
        """
        if subdir:
            image_dir = base_dir / subdir
        else:
            image_dir = base_dir

        image_dir.mkdir(parents=True, exist_ok=True)
        return image_dir
