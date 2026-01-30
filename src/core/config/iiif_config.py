# -*- coding: utf-8 -*-
"""
IIIF配置模块

提供IIIF相关配置的统一访问接口。
"""

from typing import Dict, Any, List
from .constants import IIIFConstants


class IIIFConfig:
    """IIIF配置类

    业务背景: IIIF (International Image Interoperability Framework) 是数字图像的国际标准
    设计目标: 确保生成的IIIF资源符合规范，支持各种IIIF查看器
    """

    def __init__(self):
        """初始化IIIF配置"""
        self._constants = IIIFConstants()

    @property
    def API_VERSION(self) -> str:
        """IIIF API版本"""
        return self._constants.API_VERSION

    @property
    def LANGUAGE(self) -> str:
        """语言代码"""
        return self._constants.LANGUAGE

    @property
    def LICENSE(self) -> str:
        """许可证URL"""
        return self._constants.LICENSE

    @property
    def IMAGE_SERVICE_TYPE(self) -> str:
        """图像服务类型"""
        return self._constants.IMAGE_SERVICE_TYPE

    @property
    def IMAGE_SERVICE_LEVEL(self) -> str:
        """图像服务级别"""
        return self._constants.IMAGE_SERVICE_LEVEL

    @property
    def DEFAULT_MANIFEST_LABEL(self) -> str:
        """默认清单标签"""
        return self._constants.DEFAULT_MANIFEST_LABEL

    @property
    def DEFAULT_MANIFEST_SUMMARY(self) -> str:
        """默认清单摘要"""
        return self._constants.DEFAULT_MANIFEST_SUMMARY

    @property
    def REQUIRED_STATEMENT(self) -> Dict[str, Any]:
        """必需声明"""
        return self._constants.REQUIRED_STATEMENT.copy()

    @property
    def PROVIDER(self) -> Dict[str, Any]:
        """提供者信息"""
        return self._constants.PROVIDER.copy()

    @property
    def SEE_ALSO(self) -> List[Dict[str, Any]]:
        """参考链接"""
        return [item.copy() for item in self._constants.SEE_ALSO]

    @property
    def BEHAVIOR(self) -> List[str]:
        """阅读行为"""
        return self._constants.BEHAVIOR.copy()

    @property
    def VIEWING_DIRECTION(self) -> str:
        """阅读方向"""
        return self._constants.VIEWING_DIRECTION

    @property
    def THUMBNAIL_EXTRAS(self) -> List[str]:
        """缩略图额外尺寸"""
        return self._constants.THUMBNAIL_EXTRAS.copy()

    @property
    def PRESENTATION_CONTEXT(self) -> str:
        """Presentation API上下文"""
        return self._constants.PRESENTATION_CONTEXT

    @property
    def IMAGE_CONTEXT(self) -> str:
        """Image API上下文"""
        return self._constants.IMAGE_CONTEXT

    def get_all_config(self) -> Dict[str, Any]:
        """获取所有IIIF配置"""
        return {
            'language': self.LANGUAGE,
            'api_version': self.API_VERSION,
            'license': self.LICENSE,
            'image_service_type': self.IMAGE_SERVICE_TYPE,
            'image_service_level': self.IMAGE_SERVICE_LEVEL,
            'default_manifest_label': self.DEFAULT_MANIFEST_LABEL,
            'default_manifest_summary': self.DEFAULT_MANIFEST_SUMMARY,
            'required_statement': self.REQUIRED_STATEMENT,
            'provider': self.PROVIDER,
            'see_also': self.SEE_ALSO,
            'behavior': self.BEHAVIOR,
            'viewing_direction': self.VIEWING_DIRECTION,
            'thumbnail_extras': self.THUMBNAIL_EXTRAS,
            'presentation_context': self.PRESENTATION_CONTEXT,
            'image_context': self.IMAGE_CONTEXT,
        }
