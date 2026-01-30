# -*- coding: utf-8 -*-
"""
Canvas创建模块

提供IIIF Canvas创建功能。
"""

from pathlib import Path
from typing import Dict, Any, List
from urllib.parse import quote
import logging

from PIL import Image
from iiif_prezi3 import Manifest

from ..config import IIIFConfig
from ...infrastructure.i18n.pinyin import to_pinyin

logger = logging.getLogger(__name__)


class CanvasCreator:
    """Canvas创建器

    业务目标: 为每个图像创建对应的IIIF Canvas
    设计原则: 支持多种图像服务模式（内部/外部/批处理）
    """

    def __init__(self, iiif_config: IIIFConfig):
        """
        初始化Canvas创建器

        Args:
            iiif_config: IIIF配置
        """
        self.iiif_config = iiif_config
        self.logger = logging.getLogger(f"{__name__}.CanvasCreator")

    def add_canvases_to_manifest(
        self,
        manifest: Manifest,
        images: List[Path],
        base_uri: str,
        base_image_uri: str,
        collection_label: str = None,
        issue_number: str = None,
        include_filename_extension: bool = False,
        external_mode: bool = False,
        batch_mode: bool = False
    ) -> None:
        """
        向Manifest添加Canvases，每个Canvas代表一个图像

        Args:
            manifest: IIIF Manifest对象
            images: 图像路径列表
            base_uri: 基础URI
            base_image_uri: 基础图像URI
            collection_label: 集合标签（外部模式需要）
            issue_number: 期号（外部模式需要）
            include_filename_extension: 是否包含文件扩展名（外部模式）
            external_mode: 是否为外部图像服务器模式
            batch_mode: 是否为批处理模式
        """
        for idx, image_path in enumerate(images):
            canvas_image_id = image_path.stem
            service_image_id = image_path.name if include_filename_extension else image_path.stem

            self.logger.info(f"为图像 {canvas_image_id} 创建Canvas...")

            # 计算Canvas ID
            canvas_id = f"{base_uri}/canvas/{canvas_image_id}"

            # 计算图像服务ID
            image_service_id = self._compute_image_service_id(
                base_image_uri,
                service_image_id,
                collection_label,
                issue_number,
                external_mode
            )

            # 创建Canvas
            canvas = manifest.make_canvas(id=canvas_id, label=f"Page {idx + 1}")

            # 根据模式添加图像注解
            if batch_mode:
                self._add_static_image(canvas, image_path, image_service_id, canvas_id)
            else:
                self._add_iiif_service(
                    canvas,
                    image_path,
                    image_service_id,
                    canvas_id,
                    base_image_uri
                )

    def _compute_image_service_id(
        self,
        base_image_uri: str,
        service_image_id: str,
        collection_label: str,
        issue_number: str,
        external_mode: bool
    ) -> str:
        """计算图像服务ID"""
        if external_mode and collection_label and issue_number:
            collection_slug = to_pinyin(collection_label)
            issue_slug = to_pinyin(issue_number)
            identifier = f"{collection_slug}/{issue_slug}/{service_image_id}"
            encoded_identifier = quote(identifier, safe='%2F')
            return f"{base_image_uri}/{encoded_identifier}"
        else:
            return f"{base_image_uri}/{service_image_id}"

    def _add_static_image(
        self,
        canvas,
        image_path: Path,
        image_service_id: str,
        canvas_id: str
    ) -> None:
        """
        添加静态图像（批处理模式）

        业务背景: 批处理模式下直接引用静态图片文件，不生成IIIF服务
        性能考虑: 减少瓦片生成时间，适合大量文件快速处理
        """
        image_url = f"{image_service_id}.jpg"
        thumbnail_url = image_url

        # 获取图片尺寸用于Canvas
        with Image.open(image_path) as img:
            canvas.width = img.width
            canvas.height = img.height

        # 添加图像注解
        anno_page = canvas.add_image(
            image_url=image_url,
            anno_id=f"{canvas_id}/annotation/1",
            anno_page_id=f"{canvas_id}/page/1"
        )

        # 批处理模式下不添加IIIF服务，使用静态图片
        canvas.thumbnail = [{
            "id": thumbnail_url,
            "type": "Image",
            "format": "image/jpeg"
        }]

    def _add_iiif_service(
        self,
        canvas,
        image_path: Path,
        image_service_id: str,
        canvas_id: str,
        base_image_uri: str
    ) -> None:
        """
        添加IIIF图像服务（正常模式）

        业务价值: 支持动态图像缩放和裁剪，提供更好的浏览体验
        技术标准: 符合IIIF Image API 3.0规范
        """
        # 添加图像注解
        anno_page = canvas.add_image(
            image_url=f"{image_service_id}/full/max/0/default.jpg",
            anno_id=f"{canvas_id}/annotation/1",
            anno_page_id=f"{canvas_id}/page/1"
        )

        # 设置图像服务
        image_body = anno_page.items[0].body
        image_body.make_service(
            id=image_service_id,
            type=self.iiif_config.IMAGE_SERVICE_TYPE,
            profile=self.iiif_config.IMAGE_SERVICE_LEVEL
        )

        # 设置缩略图
        canvas.thumbnail = [{
            "id": f"{image_service_id}/full/90,/0/default.jpg",
            "type": "Image",
            "format": "image/jpeg",
            "service": [{
                "id": image_service_id,
                "type": self.iiif_config.IMAGE_SERVICE_TYPE,
                "profile": self.iiif_config.IMAGE_SERVICE_LEVEL
            }]
        }]
