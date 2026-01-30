# -*- coding: utf-8 -*-
"""
Manifest构建模块

提供IIIF Manifest构建功能。
"""

from pathlib import Path
from typing import Dict, Any, List, Union, Optional
import logging

from iiif_prezi3 import Manifest, config as prezi_config

from ..config import IIIFConfig
from ..metadata import MetadataManager
from .tile_generator import TileGenerator
from .canvas_creator import CanvasCreator

logger = logging.getLogger(__name__)


class ManifestBuilder:
    """Manifest构建器

    业务目标: 创建符合IIIF Presentation API 3.0标准的Manifest
    设计原则: 分离关注点，瓦片生成、Canvas创建和Manifest构建各自独立
    """

    def __init__(self, iiif_config: IIIFConfig):
        """
        初始化Manifest构建器

        Args:
            iiif_config: IIIF配置
        """
        self.iiif_config = iiif_config
        self.metadata_manager = MetadataManager()
        self.tile_generator = TileGenerator(iiif_config)
        self.canvas_creator = CanvasCreator(iiif_config)
        self.logger = logging.getLogger(f"{__name__}.ManifestBuilder")

    def generate_iiif(
        self,
        images: List[Path],
        pdf_path: str,
        collection_label: str,
        issue_number: str,
        metadata: List[Any],
        manifest_label: Optional[str] = None,
        manifest_summary: Optional[str] = None,
        base_uri: Optional[str] = None,
        base_image_uri: Optional[str] = None,
        output_path: Optional[str] = None,
        tile_size: int = 512,
        use_external_image_server: bool = False,
        batch_mode: bool = True
    ) -> Optional[Dict[str, str]]:
        """
        生成IIIF资源，包括图像瓦片和Manifest文件

        业务流程:
        1. 计算路径和URI
        2. 处理图像（生成瓦片或复制）
        3. 创建Manifest
        4. 添加Canvases
        5. 保存Manifest文件

        Args:
            images: 图像路径列表
            pdf_path: PDF文件路径
            collection_label: 集合标签
            issue_number: 期号
            metadata: 元数据列表
            manifest_label: 清单标签
            manifest_summary: 清单摘要
            base_uri: 基础URI
            base_image_uri: 基础图像URI
            output_path: 输出路径
            tile_size: 瓦片大小
            use_external_image_server: 是否使用外部图像服务器
            batch_mode: 批处理模式

        Returns:
            Manifest信息字典，包含id和label
        """
        from ..config.paths import PathConfig
        from ...infrastructure.i18n.pinyin import to_pinyin

        # --- 1. 基础配置 ---
        if manifest_label is None:
            manifest_label = self.iiif_config.DEFAULT_MANIFEST_LABEL
        if manifest_summary is None:
            manifest_summary = self.iiif_config.DEFAULT_MANIFEST_SUMMARY

        # 设置语言
        prezi_config.configs['helpers.auto_fields.AutoLang'].auto_lang = self.iiif_config.LANGUAGE

        if output_path is None:
            output_path = PathConfig.get_default_output_dir()
        output_path = Path(output_path)

        # --- 2. 路径和URI计算 ---
        paths = self._compute_paths(
            output_path, base_uri, collection_label, issue_number,
            base_image_uri, use_external_image_server
        )

        # --- 3. 处理图像 ---
        if not use_external_image_server:
            if batch_mode:
                self.logger.info("批处理模式：直接复制图片，不生成瓦片...")
                if not self.tile_generator.copy_images_for_batch(images, paths["image_dir"]):
                    self.logger.error("错误：图片复制失败。")
                    return None
            else:
                self.logger.info("开始生成图像瓦片...")
                if not self.tile_generator.generate_tiles(
                    images, paths["image_dir"], paths["base_image_uri"], tile_size
                ):
                    self.logger.error("错误：图像瓦片生成失败。")
                    return None
        else:
            self.logger.info("外部图像服务器模式：跳过图像处理")

        # --- 4. 创建Manifest ---
        self.logger.info("开始创建IIIF Manifest...")
        manifest = self._create_manifest(
            paths["manifest_id"], manifest_label, manifest_summary, pdf_path, metadata
        )

        # --- 5. 添加Canvases ---
        self.canvas_creator.add_canvases_to_manifest(
            manifest,
            images,
            base_uri,
            paths["base_image_uri"],
            tile_size=tile_size,
            include_filename_extension=use_external_image_server,
            external_mode=use_external_image_server,
            batch_mode=batch_mode,
            collection_label=collection_label,
            issue_number=issue_number,
        )

        # --- 6. 保存 Manifest 文件 ---
        paths["manifest_dir"].mkdir(parents=True, exist_ok=True)
        manifest_file = paths["manifest_file"]
        with open(manifest_file, "w", encoding="utf-8") as f:
            f.write(manifest.json(indent=2))

        self.logger.info(f"IIIF Manifest生成成功: {manifest_file}")

        # --- 7. 返回结果 ---
        if isinstance(manifest.label, dict) and self.iiif_config.LANGUAGE in manifest.label:
            label_value = manifest.label[self.iiif_config.LANGUAGE][0] if manifest.label[
                self.iiif_config.LANGUAGE] else ""
        else:
            label_value = str(manifest.label) if manifest.label else ""

        return {
            "id": manifest.id,
            "label": label_value
        }

    def _compute_paths(
        self,
        output_path: Path,
        base_uri: str,
        collection_label: str,
        issue_number: str,
        base_image_uri_prefix: Optional[str],
        external_mode: bool
    ) -> Dict[str, Any]:
        """计算所有IIIF相关的路径和URI"""
        from ..config.paths import PathConfig
        from ...infrastructure.i18n.pinyin import to_pinyin

        if base_image_uri_prefix is None:
            base_image_uri_prefix = base_uri

        collection_slug = to_pinyin(collection_label)
        issue_slug = to_pinyin(issue_number)

        image_dir = PathConfig.get_images_dir(output_path) / collection_slug / issue_slug
        manifest_dir = PathConfig.get_issue_dir(output_path, collection_slug, issue_slug)

        if external_mode:
            base_image_uri = f"{base_image_uri_prefix}"
        else:
            base_image_uri = f"{base_image_uri_prefix}/{collection_slug}/{issue_slug}"

        manifest_id = f"{base_uri}/{PathConfig.MANIFEST_DIR_NAME}/{collection_slug}/{issue_slug}/{PathConfig.MANIFEST_FILENAME}"
        manifest_file = manifest_dir / PathConfig.MANIFEST_FILENAME

        return {
            "image_dir": image_dir,
            "manifest_dir": manifest_dir,
            "base_image_uri": base_image_uri,
            "manifest_id": manifest_id,
            "manifest_file": manifest_file
        }

    def _create_manifest(
        self,
        manifest_id: str,
        label: Union[str, Dict[str, List[str]]],
        summary: Union[str, Dict[str, List[str]]],
        pdf_path: str,
        metadata: List[Any]
    ) -> Manifest:
        """创建一个完整的IIIF Manifest对象"""
        # 标准化标签格式
        if isinstance(label, str):
            label_dict = {self.iiif_config.LANGUAGE: [label]}
        else:
            label_dict = label

        # 创建Manifest基础对象
        manifest = Manifest(id=manifest_id, label=label_dict)

        # 设置基础字段
        manifest.license = self.iiif_config.LICENSE
        manifest.requiredStatement = self.iiif_config.REQUIRED_STATEMENT
        manifest.behavior = self.iiif_config.BEHAVIOR
        manifest.viewingDirection = self.iiif_config.VIEWING_DIRECTION
        manifest.provider = self.iiif_config.PROVIDER
        manifest.seeAlso = self.iiif_config.SEE_ALSO

        # 添加卷/期元数据
        pdf_name = Path(pdf_path).stem
        manifest.add_metadata(label="卷/期", value=pdf_name)

        # 添加自定义元数据
        if metadata:
            standardized_metadata = self.metadata_manager.standardize_metadata(metadata)
            for item in standardized_metadata:
                if isinstance(item, dict) and 'label' in item and 'value' in item:
                    manifest.add_metadata(label=item['label'], value=item['value'])

        return manifest
