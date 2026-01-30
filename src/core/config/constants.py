# -*- coding: utf-8 -*-
"""
常量定义模块

定义应用程序的全局常量配置。
"""

import os
from pathlib import Path


# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Constants:
    """应用程序常量配置

    业务目标: 集中管理应用程序的全局配置，确保一致性
    设计原则: 环境敏感配置，支持开发和生产环境的差异化
    """

    # UI相关常量
    WINDOW_TITLE = "PDF转IIIF工具 v 0.1"
    WINDOW_WIDTH = 900
    WINDOW_HEIGHT = 700
    MIN_WINDOW_WIDTH = 800
    MIN_WINDOW_HEIGHT = 600

    # 日志相关常量
    LOG_CHECK_INTERVAL = 100  # 毫秒
    LOG_SEPARATOR = "=" * 50

    # 默认值
    DEFAULT_TILE_SIZE = 512
    DEFAULT_OUTPUT_DIR = str(PROJECT_ROOT / "output")

    # 应用信息
    VERSION = "0.1"
    AUTHOR = "PDF2IIIF Team"
    COPYRIGHT = "Copyright © 2024 PDF2IIIF Team. All rights reserved."
    DEFAULT_API_VERSION = "3"

    # 图像处理相关
    TILE_SIZE_OPTIONS = [256, 512, 1024]
    API_VERSION_OPTIONS = ["2", "3"]

    # 环境相关配置 - 通过环境变量区分开发和部署环境
    @staticmethod
    def get_base_uri() -> str:
        """根据环境变量获取基础URI

        业务策略: 环境敏感的URI配置，支持灵活部署
        开发环境: 本地开发服务器，便于调试和测试
        生产环境: 公共访问地址，支持外部IIIF查看器访问
        """
        env = os.getenv('IIIF_ENV', 'production')  # 默认为生产环境
        if env.lower() == 'development':
            return f"http://localhost:8000/iiif/3"
        else:
            return f"https://www.ai4dh.cn/iiif/3"

    # 保持向后兼容的默认值
    DEFAULT_BASE_URI = get_base_uri.__func__()

    # 关于信息
    ABOUT_VERSION = "0.1"
    ABOUT_TEXT = """PDF转IIIF工具 v{version}

这是一个将PDF文件转换为IIIF格式的工具。

功能:
• 从PDF提取图像
• 生成IIIF清单文件
• 创建图像瓦片金字塔
• 支持自定义配置

开发者: GitHub Copilot
"""


class IIIFConstants:
    """IIIF常量配置

    业务价值: 确保生成的IIIF资源符合国际标准，支持各种IIIF兼容的查看器
    技术选择: 使用IIIF Presentation API 3.0和Image API 3.0，支持最新功能
    """

    # 语言配置 - 支持中文内容显示
    LANGUAGE = "zh"

    # API版本
    API_VERSION = "3.0"

    # 权限配置 - 使用标准化的权利声明
    LICENSE = "https://rightsstatements.org/vocab/CNE/1.0/"

    # 图像服务配置 - 支持动态图像缩放和裁剪
    IMAGE_SERVICE_TYPE = "ImageService3"
    IMAGE_SERVICE_LEVEL = "level0"

    # 阅读行为和方向
    BEHAVIOR = ["paged"]
    VIEWING_DIRECTION = "left-to-right"

    # 缩略图配置
    THUMBNAIL_EXTRAS = [
        '/full/90,/0/default.jpg',
        '/full/200,/0/default.jpg',
        '/full/max/0/default.jpg'
    ]

    # 提供者信息
    PROVIDER = {
        "id": "https://zoutaofen.com",
        "type": "Agent",
        "label": {"zh-CN": ["韬奋纪念馆"]}
    }

    # 必需声明
    REQUIRED_STATEMENT = {
        "label": {"zh-CN": ["提供者"]},
        "value": {"zh-CN": [
            "本资源来自韬奋纪念馆，供上海图书馆开放数据竞赛研究与展示使用。"
        ]}
    }

    # 参考链接
    SEE_ALSO = [
        {
            "id": "https://www.zoutaofen.com/resource/show/101.html",
            "type": "Dataset",
            "label": {"zh-CN": ["主要刊物"]},
            "format": "text/html"
        }
    ]

    # 默认Manifest字段
    DEFAULT_MANIFEST_LABEL = "PDF转换的IIIF清单"
    DEFAULT_MANIFEST_SUMMARY = "由PDF生成的IIIF清单"

    # IIIF上下文配置 - 确保IIIF查看器正确解析资源
    PRESENTATION_CONTEXT = "https://iiif.io/api/presentation/3/context.json"
    IMAGE_CONTEXT = "https://iiif.io/api/image/3/context.json"
