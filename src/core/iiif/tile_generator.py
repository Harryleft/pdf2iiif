# -*- coding: utf-8 -*-
"""
瓦片生成模块

提供IIIF图像瓦片生成功能。
"""

from pathlib import Path
from typing import List, Optional
import logging

from iiif import IIIFStatic

from ..config import IIIFConfig

logger = logging.getLogger(__name__)


class TileGenerator:
    """瓦片生成器

    业务目标: 生成IIIF图像瓦片，支持动态缩放和裁剪
    设计原则: 使用IIIFStatic库确保符合IIIF Image API规范
    """

    def __init__(self, iiif_config: IIIFConfig):
        """
        初始化瓦片生成器

        Args:
            iiif_config: IIIF配置
        """
        self.iiif_config = iiif_config
        self.logger = logging.getLogger(f"{__name__}.TileGenerator")

    def generate_tiles(
        self,
        images: List[Path],
        image_dir: Path,
        base_image_uri: str,
        tile_size: int = 512
    ) -> bool:
        """
        生成图像瓦片

        Args:
            images: 图像路径列表
            image_dir: 输出目录
            base_image_uri: 基础图像URI
            tile_size: 瓦片大小

        Returns:
            是否成功
        """
        image_dir.mkdir(parents=True, exist_ok=True)

        try:
            tile_generator = IIIFStatic(
                dst=str(image_dir),
                prefix=base_image_uri,
                tilesize=tile_size,
                api_version=self.iiif_config.API_VERSION,
                extras=self.iiif_config.THUMBNAIL_EXTRAS
            )
        except Exception as e:
            self.logger.error(f"创建 IIIFStatic 时出错: {e}")
            return False

        for image_path in images:
            image_id = image_path.stem
            self.logger.info(f"为图像 {image_id} 生成瓦片...")

            try:
                tile_generator.generate(src=str(image_path), identifier=image_id)
            except PermissionError as e:
                if "1314" in str(e) or "特权" in str(e):
                    self.logger.warning(
                        f"权限不足，跳过符号链接创建: {e}\n"
                        "提示: 请尝试以管理员身份运行此脚本。"
                    )
                    continue
                else:
                    raise
            except Exception as e:
                self.logger.error(f"生成IIIF瓦片时出错: {e}")
                continue

        return True

    def copy_images_for_batch(
        self,
        images: List[Path],
        image_dir: Path
    ) -> bool:
        """
        批处理模式：直接复制图片文件，不生成瓦片

        业务背景: 批处理模式下，为了提高速度直接复制原始图片
        性能考虑: 跳过瓦片生成，大幅减少处理时间
        适用场景: 大量文件快速处理，后期可按需生成瓦片

        Args:
            images: 图像路径列表
            image_dir: 输出目录

        Returns:
            是否成功
        """
        import shutil

        image_dir.mkdir(parents=True, exist_ok=True)

        try:
            for image_path in images:
                self.logger.info(f"复制图片 {image_path.name}...")
                target_path = image_dir / image_path.name
                shutil.copy2(image_path, target_path)

                # 验证复制是否成功
                if target_path.exists() and target_path.stat().st_size > 0:
                    self.logger.info(f"  - 成功复制: {image_path.name}")
                else:
                    self.logger.error(f"  - 复制失败: {image_path.name}")
                    return False

            self.logger.info(f"批处理模式完成，共复制 {len(images)} 个图片文件")
            return True

        except Exception as e:
            self.logger.error(f"复制图片时出错: {e}")
            return False
