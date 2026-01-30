# -*- coding: utf-8 -*-
"""
配置导入导出模块

提供配置的导入导出功能。
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigIO:
    """配置导入导出器

    业务目标: 提供配置的持久化功能
    设计原则: 简单的键值对格式，易于手动编辑
    """

    def __init__(self):
        """初始化配置导入导出器"""
        self.logger = logging.getLogger(f"{__name__}.ConfigIO")

    def export_to_file(self, config: Any, filename: str) -> bool:
        """
        导出配置到文件

        Args:
            config: 配置对象
            filename: 文件名

        Returns:
            是否成功
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                self._write_config(f, config)
            self.logger.info(f"配置已导出到: {filename}")
            return True
        except Exception as e:
            self.logger.error(f"导出配置失败: {e}")
            return False

    def _write_config(self, f, config: Any) -> None:
        """写入配置到文件对象"""
        # 导出基本配置
        f.write(f"pdf_path={config.pdf_path.get()}\n")
        f.write(f"output_dir={config.output_dir.get()}\n")
        f.write(f"base_uri={config.base_uri.get()}\n")
        f.write(f"base_image_uri={config.base_image_uri.get()}\n")
        f.write(f"manifest_label={config.manifest_label.get()}\n")
        f.write(f"manifest_summary={config.manifest_summary.get()}\n")
        f.write(f"collection_label={config.collection_label.get()}\n")
        f.write(f"issue_number={config.issue_number.get()}\n")

        # 导出元数据
        if hasattr(config, 'metadata'):
            metadata_str = ";".join([f"{k}:{v}" for k, v in config.metadata])
            f.write(f"metadata={metadata_str}\n")

        # 导出其他配置
        f.write(f"tile_size={config.tile_size.get()}\n")
        f.write(f"api_version={config.api_version.get()}\n")
        f.write(f"generate_thumbnails={config.generate_thumbnails.get()}\n")
        f.write(f"use_external_image_server={config.use_external_image_server.get()}\n")
        f.write(f"cantaloupe_base_url={config.cantaloupe_base_url.get()}\n")

        # 导出批处理配置
        if hasattr(config, 'is_batch_mode'):
            f.write(f"is_batch_mode={config.is_batch_mode.get()}\n")
            f.write(f"batch_folder_path={config.batch_folder_path.get()}\n")
            f.write(f"max_concurrent_jobs={config.max_concurrent_jobs.get()}\n")

    def import_from_file(self, config: Any, filename: str) -> bool:
        """
        从文件导入配置

        Args:
            config: 配置对象
            filename: 文件名

        Returns:
            是否成功
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    if '=' in line:
                        key, value = line.strip().split('=', 1)
                        self._set_config_value(config, key, value)

            self.logger.info(f"配置已从文件导入: {filename}")
            return True
        except Exception as e:
            self.logger.error(f"导入配置失败: {e}")
            return False

    def _set_config_value(self, config: Any, key: str, value: str) -> None:
        """设置配置值"""
        if key == 'pdf_path':
            config.pdf_path.set(value)
        elif key == 'output_dir':
            config.output_dir.set(value)
        elif key == 'base_uri':
            config.base_uri.set(value)
        elif key == 'base_image_uri':
            config.base_image_uri.set(value)
        elif key == 'manifest_label':
            config.manifest_label.set(value)
        elif key == 'manifest_summary':
            config.manifest_summary.set(value)
        elif key == 'collection_label':
            config.collection_label.set(value)
        elif key == 'issue_number':
            config.issue_number.set(value)
        elif key == 'metadata':
            if value:
                config.metadata = [tuple(item.split(':', 1)) for item in value.split(';')]
            else:
                config.metadata = []
        elif key == 'tile_size':
            config.tile_size.set(int(value))
        elif key == 'api_version':
            config.api_version.set(value)
        elif key == 'generate_thumbnails':
            config.generate_thumbnails.set(value.lower() == 'true')
        elif key == 'use_external_image_server':
            config.use_external_image_server.set(value.lower() == 'true')
        elif key == 'cantaloupe_base_url':
            config.cantaloupe_base_url.set(value)
        elif key == 'is_batch_mode':
            if hasattr(config, 'is_batch_mode'):
                config.is_batch_mode.set(value.lower() == 'true')
        elif key == 'batch_folder_path':
            if hasattr(config, 'batch_folder_path'):
                config.batch_folder_path.set(value)
        elif key == 'max_concurrent_jobs':
            if hasattr(config, 'max_concurrent_jobs'):
                config.max_concurrent_jobs.set(int(value))

    def export_to_json(self, config: Any, filename: str) -> bool:
        """
        导出配置到JSON文件

        Args:
            config: 配置对象
            filename: 文件名

        Returns:
            是否成功
        """
        try:
            import json

            config_dict = self._config_to_dict(config)
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)

            self.logger.info(f"配置已导出到JSON: {filename}")
            return True
        except Exception as e:
            self.logger.error(f"导出JSON失败: {e}")
            return False

    def import_from_json(self, config: Any, filename: str) -> bool:
        """
        从JSON文件导入配置

        Args:
            config: 配置对象
            filename: 文件名

        Returns:
            是否成功
        """
        try:
            import json

            with open(filename, 'r', encoding='utf-8') as f:
                config_dict = json.load(f)

            self._dict_to_config(config, config_dict)

            self.logger.info(f"配置已从JSON导入: {filename}")
            return True
        except Exception as e:
            self.logger.error(f"导入JSON失败: {e}")
            return False

    def _config_to_dict(self, config: Any) -> Dict[str, Any]:
        """将配置对象转换为字典"""
        return {
            'pdf_path': config.pdf_path.get(),
            'output_dir': config.output_dir.get(),
            'base_uri': config.base_uri.get(),
            'base_image_uri': config.base_image_uri.get(),
            'manifest_label': config.manifest_label.get(),
            'manifest_summary': config.manifest_summary.get(),
            'collection_label': config.collection_label.get(),
            'issue_number': config.issue_number.get(),
            'metadata': getattr(config, 'metadata', []),
            'tile_size': config.tile_size.get(),
            'api_version': config.api_version.get(),
            'generate_thumbnails': config.generate_thumbnails.get(),
            'use_external_image_server': config.use_external_image_server.get(),
            'cantaloupe_base_url': config.cantaloupe_base_url.get(),
        }

    def _dict_to_config(self, config: Any, config_dict: Dict[str, Any]) -> None:
        """将字典应用到配置对象"""
        for key, value in config_dict.items():
            if hasattr(config, key):
                attr = getattr(config, key)
                if hasattr(attr, 'set'):
                    attr.set(value)
                else:
                    setattr(config, key, value)
