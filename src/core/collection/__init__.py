# -*- coding: utf-8 -*-
"""
集合管理模块

提供IIIF Collection的创建、管理和更新功能。
"""

from .manager import CollectionManager
from .updater import CollectionUpdater

__all__ = [
    'CollectionManager',
    'CollectionUpdater',
]
