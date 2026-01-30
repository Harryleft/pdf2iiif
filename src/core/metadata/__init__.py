# -*- coding: utf-8 -*-
"""
元数据模块

提供Manifest元数据管理功能。
"""

# from .field_manager import ManifestFieldManager  # 依赖 iiif_prezi3
from .metadata_manager import MetadataManager
from .label_generator import LabelGenerator

__all__ = [
    # 'ManifestFieldManager',  # 需要单独导入
    'MetadataManager',
    'LabelGenerator',
]
