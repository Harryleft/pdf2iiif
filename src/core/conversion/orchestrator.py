# -*- coding: utf-8 -*-
"""
转换编排模块

提供PDF到IIIF转换的编排功能。
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
import logging

from ..config import PathConfig, IIIFConfig
from ..pdf import extract_images_from_pdf
from ..iiif import ManifestBuilder
from ..collection import CollectionUpdater
from ...infrastructure.i18n.pinyin import to_pinyin

logger = logging.getLogger(__name__)


class ConversionOrchestrator:
    """转换编排器

    业务目标: 编排PDF到IIIF的完整转换流程
    设计原则: 分离业务逻辑与UI，使核心功能可复用
    """

    def __init__(self, config: Any):
        """
        初始化转换编排器

        Args:
            config: 配置对象
        """
        self.config = config
        self.iiif_config = IIIFConfig()
        self.manifest_builder = ManifestBuilder(self.iiif_config)
        self.collection_updater = CollectionUpdater()
        self.logger = logging.getLogger(f"{__name__}.ConversionOrchestrator")

        # 取消标志
        self._cancelled = False

    def convert_single(
        self,
        pdf_path: str,
        collection_label: str,
        issue_number: str,
        metadata: List[Any],
        manifest_label: str,
        manifest_summary: str,
        update_collection: bool = True,
        observer: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        转换单个PDF文件

        业务流程:
        1. 提取图像
        2. 外部模式下持久化
        3. 生成Manifest
        4. 更新集合

        Args:
            pdf_path: PDF文件路径
            collection_label: 集合标签
            issue_number: 期号
            metadata: 元数据列表
            manifest_label: 清单标签
            manifest_summary: 清单摘要
            update_collection: 是否更新集合
            observer: 转换观察者（可选）

        Returns:
            转换结果字典
        """
        images = None
        temp_dir = None
        manifest_info = None

        try:
            if observer:
                observer.on_progress(10, "从PDF提取图像...")

            # 1) 提取图像
            images, temp_dir = self._extract_images(pdf_path)
            if not images:
                return {"success": False, "image_count": 0, "manifest_info": None}

            if observer:
                observer.on_progress(30, f"成功提取 {len(images)} 个图像")

            # 2) 外部模式下持久化
            use_external = bool(getattr(self.config, 'use_external_image_server').get())
            if use_external:
                if observer:
                    observer.on_progress(40, "外部图像服务器模式：持久化图像...")
                ok, images = self._persist_if_external(images, collection_label, issue_number)
                if not ok:
                    return {"success": False, "image_count": 0, "manifest_info": None}

            # 3) 计算 base_image_uri
            base_image_uri = self._compute_base_image_uri(use_external)

            # 4) 生成 Manifest
            if observer:
                observer.on_progress(50, "生成IIIF清单和瓦片...")

            manifest_info = self._generate_manifest(
                images, pdf_path, collection_label, issue_number,
                metadata, manifest_label, manifest_summary, base_image_uri, use_external
            )

            # 5) 更新集合
            if update_collection and manifest_info:
                if observer:
                    observer.on_progress(80, "更新集合...")

                self._update_collection(collection_label, manifest_info)

            if observer:
                observer.on_progress(100, "转换完成!")

            return {
                "success": True,
                "image_count": len(images),
                "manifest_info": manifest_info
            }

        except Exception as e:
            self.logger.error(f"处理PDF时发生错误: {e}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "image_count": len(images) if images else 0,
                "manifest_info": None
            }
        finally:
            # 清理临时目录
            if temp_dir:
                try:
                    self._cleanup_temp(temp_dir)
                except Exception as cleanup_error:
                    self.logger.error(f"清理临时目录时发生错误: {cleanup_error}")

    def cancel_conversion(self) -> None:
        """取消当前转换任务"""
        self._cancelled = True
        self.logger.info("转换任务已取消")

    def _extract_images(self, pdf_path: str):
        """从PDF提取图像"""
        try:
            with extract_images_from_pdf(pdf_path) as (images, temp_dir):
                if not images:
                    self.logger.warning("没有从PDF中提取到图像")
                    return [], None
                self.logger.info(f"成功提取 {len(images)} 个图像")
                return images, temp_dir
        except Exception as e:
            self.logger.error(f"提取图像时发生错误: {e}")
            return [], None

    def _persist_if_external(
        self,
        images: List[Path],
        collection_label: str,
        issue_number: str
    ):
        """在外部图像服务器模式下持久化图像文件"""
        try:
            collection_slug = to_pinyin(collection_label)
            issue_slug = to_pinyin(issue_number)
            raw_root = Path(self.config.output_dir.get()) / PathConfig.RAW_IMAGES_DIR_NAME / collection_slug / issue_slug
            raw_root.mkdir(parents=True, exist_ok=True)

            self.logger.info(f"外部图像服务器模式：持久化图像到 {raw_root}")

            import shutil
            persisted_images = []
            for img in images:
                target = raw_root / img.name
                shutil.copy2(img, target)
                persisted_images.append(target)

            return True, persisted_images

        except Exception as persist_error:
            self.logger.error(f"持久化图像失败: {persist_error}")
            return False, []

    def _compute_base_image_uri(self, use_external: bool) -> str:
        """计算基础图像URI"""
        if not use_external:
            return self.config.base_image_uri.get()

        cantaloupe_base = self.config.cantaloupe_base_url.get()
        ver_major = str(self.config.api_version.get()).split('.')[0]
        if not ver_major:
            ver_major = '3'
        return f"{cantaloupe_base}/iiif/{ver_major}"

    def _generate_manifest(
        self,
        images: List[Path],
        pdf_path: str,
        collection_label: str,
        issue_number: str,
        metadata: List[Any],
        manifest_label: str,
        manifest_summary: str,
        base_image_uri: str,
        use_external: bool
    ):
        """生成IIIF清单文件和图像瓦片"""
        return self.manifest_builder.generate_iiif(
            images=images,
            pdf=pdf_path,
            collection_label=collection_label,
            issue_number=issue_number,
            metadata=metadata,
            manifest_label=manifest_label,
            manifest_summary=manifest_summary,
            base_uri=self.config.base_uri.get(),
            base_image_uri=base_image_uri,
            output_path=self.config.output_dir.get(),
            tile_size=self.config.tile_size.get(),
            use_external_image_server=use_external
        )

    def _update_collection(self, collection_label: str, manifest_info: Dict[str, str]) -> None:
        """更新集合"""
        self.logger.info("更新报刊Collection...")
        collection_slug = to_pinyin(collection_label)
        collection_path = Path(self.config.output_dir.get()) / 'iiif' / PathConfig.MANIFEST_DIR_NAME / collection_slug / 'collection.json'

        self.collection_updater.update_newspaper_collection(
            collection_path=collection_path,
            collection_label=collection_label,
            manifest_info=manifest_info,
            base_uri=self.config.base_uri.get(),
        )

        # 自动更新顶级集合
        self.logger.info("自动发现并更新顶级集合...")
        try:
            self.collection_updater.update_top_level_collection(
                output_dir=Path(self.config.output_dir.get()),
                base_uri=self.config.base_uri.get(),
                auto_discover=True
            )
        except Exception as e:
            self.logger.error(f"自动更新顶级集合失败: {e}")

    def _cleanup_temp(self, temp_dir: Path) -> None:
        """清理临时目录"""
        if temp_dir and temp_dir.exists():
            try:
                import shutil
                shutil.rmtree(temp_dir)
                self.logger.info(f"已清理临时目录: {temp_dir}")
            except Exception as cleanup_error:
                self.logger.error(f"清理临时目录失败: {cleanup_error}")

    def check_pdf_processed(self, pdf_file: str) -> bool:
        """检查PDF文件是否已处理"""
        try:
            pdf_path = Path(pdf_file)
            file_issue_number = pdf_path.stem
            file_collection_label = pdf_path.parent.name

            collection_slug = to_pinyin(file_collection_label)
            issue_slug = to_pinyin(file_issue_number)
            output_dir = Path(self.config.output_dir.get())
            manifest_path = output_dir / "iiif" / collection_slug / issue_slug / "manifest.json"

            return manifest_path.exists()

        except Exception as e:
            self.logger.error(f"检查文件 {Path(pdf_file).name} 处理状态时出错: {str(e)}")
            return False
