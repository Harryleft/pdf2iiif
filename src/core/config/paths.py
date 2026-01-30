# -*- coding: utf-8 -*-
"""
路径配置模块

定义IIIF文件路径配置。
"""

from pathlib import Path


class PathConfig:
    """IIIF文件路径配置

    业务目标: 标准化IIIF资源存储结构，确保符合IIIF规范
    设计原则: 层次化目录结构，支持大量文件的有序管理
    """

    IIIF_DIR_NAME = "iiif"  # IIIF资源根目录
    MANIFEST_DIR_NAME = "manifests"  # 清单文件目录
    IMAGES_DIR_NAME = "images"  # 图像资源目录
    RAW_IMAGES_DIR_NAME = "raw_images"  # 原始图像目录
    IMAGE_SUBDIR_NAME = "00"  # 图像子目录名称 - 固定为00符合IIIF规范
    COLLECTION_FILENAME = "collection.json"  # 集合清单文件名
    MANIFEST_FILENAME = "manifest.json"  # 单个文档清单文件名

    @staticmethod
    def get_default_output_dir() -> str:
        """获取默认输出目录"""
        from .constants import PROJECT_ROOT
        return str(PROJECT_ROOT / "output")

    @staticmethod
    def get_iiif_dir(output_dir: Path) -> Path:
        """获取IIIF目录路径"""
        return output_dir / PathConfig.IIIF_DIR_NAME

    @staticmethod
    def get_manifests_dir(output_dir: Path) -> Path:
        """获取清单目录路径"""
        return PathConfig.get_iiif_dir(output_dir) / PathConfig.MANIFEST_DIR_NAME

    @staticmethod
    def get_images_dir(output_dir: Path) -> Path:
        """获取图像目录路径"""
        return PathConfig.get_iiif_dir(output_dir) / PathConfig.IMAGES_DIR_NAME

    @staticmethod
    def get_raw_images_dir(output_dir: Path) -> Path:
        """获取原始图像目录路径"""
        return PathConfig.get_iiif_dir(output_dir) / PathConfig.RAW_IMAGES_DIR_NAME

    @staticmethod
    def get_collection_dir(output_dir: Path, collection_slug: str) -> Path:
        """获取集合目录路径"""
        return PathConfig.get_manifests_dir(output_dir) / collection_slug

    @staticmethod
    def get_issue_dir(output_dir: Path, collection_slug: str, issue_slug: str) -> Path:
        """获取期次目录路径"""
        return PathConfig.get_collection_dir(output_dir, collection_slug) / issue_slug

    @staticmethod
    def get_collection_path(output_dir: Path, collection_slug: str) -> Path:
        """获取集合文件路径"""
        return PathConfig.get_collection_dir(output_dir, collection_slug) / PathConfig.COLLECTION_FILENAME

    @staticmethod
    def get_manifest_path(output_dir: Path, collection_slug: str, issue_slug: str) -> Path:
        """获取清单文件路径"""
        return PathConfig.get_issue_dir(output_dir, collection_slug, issue_slug) / PathConfig.MANIFEST_FILENAME
