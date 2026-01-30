# -*- coding: utf-8 -*-
"""
适配器模块

提供CLI和GUI适配器访问核心业务功能。
"""

from .cli import CLIAdapter, main as cli_main
from .gui import PDF2IIIFApp, create_app, main as gui_main

__all__ = [
    'CLIAdapter',
    'cli_main',
    'PDF2IIIFApp',
    'create_app',
    'gui_main',
]
