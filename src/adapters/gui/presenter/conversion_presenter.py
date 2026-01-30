# -*- coding: utf-8 -*-
"""
转换展示器

专门处理转换相关的展示逻辑。
"""

import threading
from typing import Dict, Any, Optional
from pathlib import Path

from ...core.conversion.orchestrator import ConversionOrchestrator
from ...interfaces import UIPresenter


class ConversionPresenter(UIPresenter):
    """转换展示器 - 专门处理转换相关的展示逻辑

    业务目标: 将转换相关的展示逻辑从主展示器中分离
    设计原则: 单一职责，便于维护
    """

    def __init__(self, root, config, log_manager):
        """
        初始化转换展示器

        Args:
            root: Tkinter根窗口
            config: 配置对象
            log_manager: 日志管理器
        """
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.observers = []

        self.conversion_orchestrator = ConversionOrchestrator(config)

    def initialize(self) -> None:
        """初始化展示器"""
        pass

    def start_conversion(
        self,
        pdf_path: str,
        collection_label: str,
        issue_number: str,
        metadata: list,
        manifest_label: str,
        manifest_summary: str
    ) -> None:
        """
        启动转换

        Args:
            pdf_path: PDF文件路径
            collection_label: 集合标签
            issue_number: 期号
            metadata: 元数据列表
            manifest_label: 清单标签
            manifest_summary: 清单摘要
        """
        thread = threading.Thread(
            target=self._conversion_thread,
            args=(pdf_path, collection_label, issue_number, metadata, manifest_label, manifest_summary)
        )
        thread.daemon = True
        thread.start()

    def _conversion_thread(
        self,
        pdf_path: str,
        collection_label: str,
        issue_number: str,
        metadata: list,
        manifest_label: str,
        manifest_summary: str
    ) -> None:
        """转换线程"""
        try:
            self._notify_observers('on_conversion_start')

            result = self.conversion_orchestrator.convert_single(
                pdf_path=pdf_path,
                collection_label=collection_label,
                issue_number=issue_number,
                metadata=metadata,
                manifest_label=manifest_label,
                manifest_summary=manifest_summary,
                observer=self
            )

            self.root.after(0, lambda: self._notify_observers('on_conversion_complete', result=result))

        except Exception as e:
            self.root.after(0, lambda: self._notify_observers('on_conversion_error', error=e))

    def attach_observer(self, observer) -> None:
        """附加观察者"""
        if observer not in self.observers:
            self.observers.append(observer)

    def detach_observer(self, observer) -> None:
        """分离观察者"""
        if observer in self.observers:
            self.observers.remove(observer)

    def on_file_selected(self, file_path: str) -> None:
        """文件选择时调用"""
        pass

    def on_folder_selected(self, folder_path: str) -> None:
        """文件夹选择时调用"""
        pass

    def on_convert_click(self) -> None:
        """转换按钮点击时调用"""
        pass

    def on_settings_change(self, key: str, value: Any) -> None:
        """设置变更时调用"""
        pass

    def _notify_observers(self, method: str, **kwargs) -> None:
        """通知所有观察者"""
        for observer in self.observers:
            getattr(observer, method)(**kwargs)

    # UIObserver接口实现
    def on_conversion_start(self) -> None:
        """转换开始时调用"""
        pass

    def on_conversion_progress(self, progress: int, message: str) -> None:
        """转换进度更新时调用"""
        self._notify_observers('on_conversion_progress', progress=progress, message=message)

    def on_conversion_complete(self, result: Dict[str, Any]) -> None:
        """转换完成时调用"""
        pass

    def on_conversion_error(self, error: Exception) -> None:
        """转换出错时调用"""
        self._notify_observers('on_conversion_error', error=error)

    def on_log_message(self, message: str) -> None:
        """日志消息回调"""
        self._notify_observers('on_log_message', message=message)
