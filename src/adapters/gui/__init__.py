# -*- coding: utf-8 -*-
"""
GUI适配器模块

提供图形用户界面访问核心业务功能。
"""

from .app import PDF2IIIFApp, create_app, main
from .presenter import MainPresenter, ConversionPresenter
from .views import MainView

__all__ = [
    'PDF2IIIFApp',
    'create_app',
    'main',
    'MainPresenter',
    'ConversionPresenter',
    'MainView',
]
