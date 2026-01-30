# -*- coding: utf-8 -*-
"""
拼音转换模块

提供中文转拼音的功能。
"""

from pypinyin import pinyin, Style


def to_pinyin(text: str) -> str:
    """
    将文本转换为拼音字符串，用作URL slug

    业务价值: 确保中文URL的兼容性和国际化支持
    应用场景: IIIF资源路径、文件名等需要URL-safe的场景

    Args:
        text: 输入文本

    Returns:
        拼音字符串
    """
    return "".join(item[0] for item in pinyin(text, style=Style.NORMAL))
