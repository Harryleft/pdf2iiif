# -*- coding: utf-8 -*-
"""
UI观察者接口

定义UI与业务逻辑之间的观察者模式接口。
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable
from pathlib import Path


class UIObserver(ABC):
    """UI观察者 - 接收业务层的状态更新"""

    @abstractmethod
    def on_conversion_start(self) -> None:
        """转换开始时调用"""
        pass

    @abstractmethod
    def on_conversion_progress(self, progress: int, message: str) -> None:
        """
        转换进度更新时调用

        Args:
            progress: 进度百分比 (0-100)
            message: 进度消息
        """
        pass

    @abstractmethod
    def on_conversion_complete(self, result: Dict[str, Any]) -> None:
        """
        转换完成时调用

        Args:
            result: 转换结果
        """
        pass

    @abstractmethod
    def on_conversion_error(self, error: Exception) -> None:
        """
        转换出错时调用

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


class UIPresenter(ABC):
    """UI展示器接口 - 连接视图和业务逻辑"""

    @abstractmethod
    def initialize(self) -> None:
        """初始化展示器"""
        pass

    @abstractmethod
    def on_file_selected(self, file_path: str) -> None:
        """
        文件选择时调用

        Args:
            file_path: 选中的文件路径
        """
        pass

    @abstractmethod
    def on_folder_selected(self, folder_path: str) -> None:
        """
        文件夹选择时调用

        Args:
            folder_path: 选中的文件夹路径
        """
        pass

    @abstractmethod
    def on_convert_click(self) -> None:
        """转换按钮点击时调用"""
        pass

    @abstractmethod
    def on_settings_change(self, key: str, value: Any) -> None:
        """
        设置变更时调用

        Args:
            key: 设置项键名
            value: 新值
        """
        pass

    @abstractmethod
    def attach_observer(self, observer: UIObserver) -> None:
        """
        附加观察者

        Args:
            observer: UI观察者实例
        """
        pass

    @abstractmethod
    def detach_observer(self, observer: UIObserver) -> None:
        """
        分离观察者

        Args:
            observer: UI观察者实例
        """
        pass


class UIView(ABC):
    """UI视图接口 - 定义视图必须实现的方法"""

    @abstractmethod
    def setup_ui(self) -> None:
        """设置UI界面"""
        pass

    @abstractmethod
    def show_progress(self, show: bool) -> None:
        """
        显示/隐藏进度条

        Args:
            show: 是否显示
        """
        pass

    @abstractmethod
    def update_progress(self, progress: int) -> None:
        """
        更新进度条

        Args:
            progress: 进度百分比 (0-100)
        """
        pass

    @abstractmethod
    def show_error(self, message: str) -> None:
        """
        显示错误消息

        Args:
            message: 错误消息
        """
        pass

    @abstractmethod
    def show_info(self, message: str) -> None:
        """
        显示信息消息

        Args:
            message: 信息消息
        """
        pass

    @abstractmethod
    def log_message(self, message: str) -> None:
        """
        记录日志消息

        Args:
            message: 日志消息
        """
        pass

    @abstractmethod
    def get_setting_value(self, key: str) -> Any:
        """
        获取设置值

        Args:
            key: 设置项键名

        Returns:
            设置值
        """
        pass

    @abstractmethod
    def set_setting_value(self, key: str, value: Any) -> None:
        """
        设置设置值

        Args:
            key: 设置项键名
            value: 新值
        """
        pass

    @abstractmethod
    def bind_event(self, event: str, callback: Callable) -> None:
        """
        绑定事件回调

        Args:
            event: 事件名称
            callback: 回调函数
        """
        pass
