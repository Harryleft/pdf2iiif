# -*- coding: utf-8 -*-
"""
核心模块

提供核心业务逻辑的统一访问接口。

注意: 某些模块依赖 iiif_prezi3，使用时需要单独导入
"""

from .config import Constants, IIIFConstants, PROJECT_ROOT, PathConfig, IIIFConfig, ConfigValidator
from .pdf import extract_images_from_pdf, PDFExtractor, ImageProcessor
# from .iiif import ManifestBuilder, TileGenerator, CanvasCreator  # 依赖 iiif_prezi3
# from .collection import CollectionManager, CollectionUpdater  # 依赖 iiif_prezi3
from .metadata import MetadataManager, LabelGenerator
# from .metadata import ManifestFieldManager  # 依赖 iiif_prezi3
# from .conversion import ConversionOrchestrator, ConversionPipeline, ConversionContext  # 依赖 iiif_prezi3
from .batch import BatchProcessor, ResourceMonitor

__all__ = [
    # 配置
    'Constants',
    'IIIFConstants',
    'PROJECT_ROOT',
    'PathConfig',
    'IIIFConfig',
    'ConfigValidator',
    # PDF处理
    'extract_images_from_pdf',
    'PDFExtractor',
    'ImageProcessor',
    # IIIF生成 - 需要单独导入
    # 'ManifestBuilder',
    # 'TileGenerator',
    # 'CanvasCreator',
    # 集合管理 - 需要单独导入
    # 'CollectionManager',
    # 'CollectionUpdater',
    # 元数据
    # 'ManifestFieldManager',  # 需要单独导入
    'MetadataManager',
    'LabelGenerator',
    # 转换编排 - 需要单独导入
    # 'ConversionOrchestrator',
    # 'ConversionPipeline',
    # 'ConversionContext',
    # 批处理
    'BatchProcessor',
    'ResourceMonitor',
]
