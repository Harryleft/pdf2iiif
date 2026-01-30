# -*- coding: utf-8 -*-
"""
配置接口

定义配置管理的抽象接口。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional


class PathConfig(ABC):
    """路径配置接口"""

    @property
    @abstractmethod
    def IIIF_DIR_NAME(self) -> str:
        """IIIF资源根目录名称"""
        pass

    @property
    @abstractmethod
    def MANIFEST_DIR_NAME(self) -> str:
        """清单文件目录名称"""
        pass

    @property
    @abstractmethod
    def IMAGES_DIR_NAME(self) -> str:
        """图像资源目录名称"""
        pass

    @property
    @abstractmethod
    def RAW_IMAGES_DIR_NAME(self) -> str:
        """原始图像目录名称"""
        pass

    @property
    @abstractmethod
    def COLLECTION_FILENAME(self) -> str:
        """集合清单文件名"""
        pass

    @property
    @abstractmethod
    def MANIFEST_FILENAME(self) -> str:
        """单个文档清单文件名"""
        pass


class IIIFConfig(ABC):
    """IIIF配置接口"""

    @property
    @abstractmethod
    def API_VERSION(self) -> str:
        """IIIF API版本"""
        pass

    @property
    @abstractmethod
    def LANGUAGE(self) -> str:
        """语言代码"""
        pass

    @property
    @abstractmethod
    def LICENSE(self) -> str:
        """许可证URL"""
        pass

    @property
    @abstractmethod
    def IMAGE_SERVICE_TYPE(self) -> str:
        """图像服务类型"""
        pass

    @property
    @abstractmethod
    def IMAGE_SERVICE_LEVEL(self) -> str:
        """图像服务级别"""
        pass

    @property
    @abstractmethod
    def DEFAULT_MANIFEST_LABEL(self) -> str:
        """默认清单标签"""
        pass

    @property
    @abstractmethod
    def DEFAULT_MANIFEST_SUMMARY(self) -> str:
        """默认清单摘要"""
        pass

    @property
    @abstractmethod
    def REQUIRED_STATEMENT(self) -> Dict[str, Any]:
        """必需声明"""
        pass

    @property
    @abstractmethod
    def PROVIDER(self) -> Dict[str, Any]:
        """提供者信息"""
        pass

    @property
    @abstractmethod
    def BEHAVIOR(self) -> List[str]:
        """阅读行为"""
        pass

    @property
    @abstractmethod
    def VIEWING_DIRECTION(self) -> str:
        """阅读方向"""
        pass

    @property
    @abstractmethod
    def THUMBNAIL_EXTRAS(self) -> List[str]:
        """缩略图额外尺寸"""
        pass
