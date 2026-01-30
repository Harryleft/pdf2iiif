# -*- coding: utf-8 -*-
"""
配置验证模块

提供配置项的验证功能。
"""

import os
from pathlib import Path
from typing import List, Any
from urllib.parse import urlparse


class ConfigValidator:
    """配置验证器

    业务目标: 在转换开始前确保所有配置正确，避免中途失败
    验证策略: 全面检查各个配置项，提供详细的错误信息
    """

    @staticmethod
    def validate_tile_size(tile_size: int) -> bool:
        """
        验证瓦片大小

        业务背景: IIIF瓦片大小影响图像加载性能和查看体验
        技术限制: 只支持标准的2的幂次方尺寸，确保兼容性
        推荐选择: 512px在性能和效果之间取得良好平衡

        Args:
            tile_size: 瓦片大小

        Returns:
            是否有效

        Raises:
            ValueError: 瓦片大小无效时抛出
        """
        valid_sizes = [256, 512, 1024]
        if tile_size not in valid_sizes:
            raise ValueError(
                f"瓦片大小必须是 {valid_sizes} 之一，当前值: {tile_size}")
        return True

    @staticmethod
    def validate_api_version(api_version: str) -> bool:
        """
        验证API版本

        Args:
            api_version: API版本

        Returns:
            是否有效

        Raises:
            ValueError: API版本无效时抛出
        """
        valid_versions = ["2", "3"]
        if api_version not in valid_versions:
            raise ValueError(
                f"API版本必须是 {valid_versions} 之一，当前值: {api_version}")
        return True

    @staticmethod
    def validate_concurrent_jobs(concurrent_jobs: int) -> bool:
        """
        验证并发任务数

        业务考虑: 批处理效率与系统稳定性的平衡
        安全策略: 基于CPU核心数动态计算安全上限
        性能优化: 保留一个CPU核心给系统和其他进程

        Args:
            concurrent_jobs: 并发任务数

        Returns:
            是否有效

        Raises:
            ValueError: 并发任务数无效时抛出
        """
        cpu_count = os.cpu_count() or 2
        max_safe = max(1, min(cpu_count - 1, 8))  # 最多8个，至少1个

        if not isinstance(concurrent_jobs, int) or concurrent_jobs < 1:
            raise ValueError(
                f"并发任务数必须是正整数，当前值: {concurrent_jobs}")

        if concurrent_jobs > max_safe:
            raise ValueError(
                f"并发任务数不能超过 {max_safe}（基于CPU核心数），当前值: {concurrent_jobs}")

        return True

    @staticmethod
    def validate_uri(uri: str) -> bool:
        """
        验证URI格式

        Args:
            uri: URI字符串

        Returns:
            是否有效

        Raises:
            ValueError: URI无效时抛出
        """
        if not uri or not isinstance(uri, str):
            raise ValueError("URI不能为空")

        try:
            result = urlparse(uri)
            if not all([result.scheme, result.netloc]):
                raise ValueError("URI必须包含协议和域名")

            if result.scheme not in ['http', 'https']:
                raise ValueError("URI协议必须是 http 或 https")

        except Exception as e:
            raise ValueError(f"URI格式无效: {e}")

        return True

    @staticmethod
    def validate_cantaloupe_url(url: str) -> bool:
        """
        验证Cantaloupe URL

        Args:
            url: Cantaloupe URL

        Returns:
            是否有效

        Raises:
            ValueError: URL无效时抛出
        """
        ConfigValidator.validate_uri(url)

        # 额外检查Cantaloupe特定的路径
        result = urlparse(url)

        # 检查是否包含IIIF路径
        if 'iiif' not in result.path.lower():
            raise ValueError("Cantaloupe URL应包含IIIF路径")

        return True

    @staticmethod
    def validate_output_dir(output_dir: str) -> bool:
        """
        验证输出目录

        Args:
            output_dir: 输出目录路径

        Returns:
            是否有效

        Raises:
            ValueError: 输出目录无效时抛出
        """
        if not output_dir:
            raise ValueError("输出目录不能为空")

        try:
            path = Path(output_dir)

            # 检查路径长度
            if len(str(path)) > 260:  # Windows路径长度限制
                raise ValueError("输出路径过长")

            # 检查是否为绝对路径
            if not path.is_absolute():
                raise ValueError("输出目录必须是绝对路径")

            # 检查父目录是否存在
            if path.parent.exists() and not os.access(path.parent, os.W_OK):
                raise ValueError("输出目录父目录没有写入权限")

        except Exception as e:
            raise ValueError(f"输出目录验证失败: {e}")

        return True

    @staticmethod
    def validate_all(config: Any) -> List[str]:
        """
        验证所有配置项

        Args:
            config: 配置对象

        Returns:
            错误信息列表，空列表表示验证通过
        """
        errors = []

        # 验证瓦片大小
        try:
            ConfigValidator.validate_tile_size(config.tile_size.get())
        except ValueError as e:
            errors.append(f"瓦片大小: {e}")

        # 验证API版本
        try:
            ConfigValidator.validate_api_version(config.api_version.get())
        except ValueError as e:
            errors.append(f"API版本: {e}")

        # 验证并发任务数
        try:
            ConfigValidator.validate_concurrent_jobs(config.max_concurrent_jobs.get())
        except ValueError as e:
            errors.append(f"并发任务数: {e}")

        # 验证URI
        try:
            ConfigValidator.validate_uri(config.base_uri.get())
        except ValueError as e:
            errors.append(f"基础URI: {e}")

        try:
            ConfigValidator.validate_uri(config.base_image_uri.get())
        except ValueError as e:
            errors.append(f"基础图像URI: {e}")

        # 验证外部服务器配置
        if config.use_external_image_server.get():
            try:
                ConfigValidator.validate_cantaloupe_url(config.cantaloupe_base_url.get())
            except ValueError as e:
                errors.append(f"Cantaloupe URL: {e}")

        # 验证路径
        try:
            if config.output_dir.get():
                ConfigValidator.validate_output_dir(config.output_dir.get())
        except ValueError as e:
            errors.append(f"输出目录: {e}")

        return errors
