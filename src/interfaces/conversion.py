# -*- coding: utf-8 -*-
"""
转换服务接口

定义转换服务的抽象接口，实现业务逻辑与UI层的解耦。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pathlib import Path


class ConversionObserver(ABC):
    """转换观察者接口 - 用于接收转换过程中的状态更新"""

    @abstractmethod
    def on_progress(self, progress: int, message: str) -> None:
        """
        转换进度更新回调

        Args:
            progress: 进度百分比 (0-100)
            message: 进度消息
        """
        pass

    @abstractmethod
    def on_complete(self, result: Dict[str, Any]) -> None:
        """
        转换完成回调

        Args:
            result: 转换结果字典，包含 success, image_count, manifest_info 等
        """
        pass

    @abstractmethod
    def on_error(self, error: Exception) -> None:
        """
        转换错误回调

        Args:
            error: 发生的异常
        """
        pass

    @abstractmethod
    def on_log_message(self, message: str) -> None:
        """
        日志消息回调

        Args:
            message: 日志消息
        """
        pass


class ConversionService(ABC):
    """转换服务接口 - 定义核心转换业务逻辑"""

    @abstractmethod
    def convert_single(
        self,
        pdf_path: Path,
        collection_label: str,
        issue_number: str,
        metadata: List[Any],
        manifest_label: str,
        manifest_summary: str,
        observer: Optional[ConversionObserver] = None
    ) -> Dict[str, Any]:
        """
        转换单个PDF文件

        Args:
            pdf_path: PDF文件路径
            collection_label: 集合标签
            issue_number: 期号
            metadata: 元数据列表
            manifest_label: 清单标签
            manifest_summary: 清单摘要
            observer: 转换观察者（可选）

        Returns:
            转换结果字典，包含:
            - success: 是否成功
            - image_count: 图像数量
            - manifest_info: 清单信息
        """
        pass

    @abstractmethod
    def convert_batch(
        self,
        pdf_files: List[Path],
        collection_label: str,
        metadata: List[Any],
        observer: Optional[ConversionObserver] = None
    ) -> Dict[str, Any]:
        """
        批量转换PDF文件

        Args:
            pdf_files: PDF文件路径列表
            collection_label: 集合标签
            metadata: 元数据列表
            observer: 转换观察者（可选）

        Returns:
            批处理结果字典，包含:
            - total_count: 总文件数
            - successful: 成功数量
            - failed: 失败数量
            - skipped: 跳过数量
            - manifest_infos: 清单信息列表
        """
        pass

    @abstractmethod
    def cancel_conversion(self) -> None:
        """取消当前转换任务"""
        pass


class ConfigValidator(ABC):
    """配置验证器接口"""

    @abstractmethod
    def validate_all(self) -> List[str]:
        """
        验证所有配置项

        Returns:
            错误信息列表，空列表表示验证通过
        """
        pass

    @abstractmethod
    def validate_tile_size(self, tile_size: int) -> bool:
        """验证瓦片大小"""
        pass

    @abstractmethod
    def validate_api_version(self, api_version: str) -> bool:
        """验证API版本"""
        pass

    @abstractmethod
    def validate_uri(self, uri: str) -> bool:
        """验证URI格式"""
        pass

    @abstractmethod
    def validate_output_dir(self, output_dir: str) -> bool:
        """验证输出目录"""
        pass


class ConfigIO(ABC):
    """配置导入导出接口"""

    @abstractmethod
    def export_to_file(self, filename: str) -> None:
        """导出配置到文件"""
        pass

    @abstractmethod
    def import_from_file(self, filename: str) -> None:
        """从文件导入配置"""
        pass

    @abstractmethod
    def reset_to_defaults(self) -> None:
        """重置为默认配置"""
        pass
