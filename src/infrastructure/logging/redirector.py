# -*- coding: utf-8 -*-
"""
输出重定向模块

提供标准输出重定向功能。
"""

from typing import Callable


class StdoutRedirector:
    """将print输出重定向到指定函数的类"""

    def __init__(self, log_func: Callable[[str], None]):
        """
        初始化重定向器

        Args:
            log_func: 日志记录函数
        """
        self.log_func = log_func

    def write(self, message: str) -> None:
        """
        写入消息

        Args:
            message: 消息内容
        """
        if message.strip():
            self.log_func(message.strip())

    def flush(self) -> None:
        """刷新（空实现，保持接口兼容）"""
        pass

    def isatty(self) -> bool:
        """返回是否为终端（总是返回False）"""
        return False


class TeeOutput:
    """同时输出到多个目标的类

    业务目标: 同时输出到日志和标准输出
    设计原则: 支持任意数量的输出目标
    """

    def __init__(self, *outputs):
        """
        初始化Tee输出

        Args:
            *outputs: 输出目标列表
        """
        self.outputs = outputs

    def write(self, message: str) -> None:
        """
        写入消息到所有输出目标

        Args:
            message: 消息内容
        """
        for output in self.outputs:
            output.write(message)

    def flush(self) -> None:
        """刷新所有输出目标"""
        for output in self.outputs:
            output.flush()

    def isatty(self) -> bool:
        """返回是否为终端（任一目标为终端即返回True）"""
        return any(getattr(output, 'isatty', lambda: False)() for output in self.outputs)


def create_tee_stdout(log_func: Callable[[str], None]) -> 'TeeOutput':
    """
    创建同时输出到日志和控制台的标准输出

    Args:
        log_func: 日志记录函数

    Returns:
        TeeOutput实例
    """
    import sys
    return TeeOutput(
        StdoutRedirector(log_func),
        sys.__stdout__  # 使用原始标准输出
    )
