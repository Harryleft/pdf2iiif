# -*- coding: utf-8 -*-
"""
日志核心模块

提供日志记录的核心功能。
"""

import queue
import threading
from typing import Optional, Callable, Any
import logging

logger = logging.getLogger(__name__)


class LogManager:
    """日志管理类，负责处理日志记录和显示

    业务目标: 提供线程安全的日志记录和显示
    设计原则: 使用队列缓冲，避免阻塞主线程
    """

    def __init__(self, root=None, max_queue_size: int = 10000):
        """
        初始化日志管理器

        Args:
            root: Tkinter根窗口（可选）
            max_queue_size: 队列最大大小
        """
        self.root = root
        self.log_queue = queue.Queue(maxsize=max_queue_size)
        self.log_text = None
        self.status_label = None
        self._log_lock = threading.Lock()
        self.max_log_lines = 1000
        self.log_lines_count = 0
        self._stop_event = threading.Event()
        self._main_thread_id = threading.get_ident()
        self.logger = logging.getLogger(f"{__name__}.LogManager")

    def setup_log_area(self, parent):
        """设置日志显示区域"""
        import tkinter as tk
        from tkinter import scrolledtext, ttk

        log_frame = tk.LabelFrame(parent, text="处理日志")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

        inner_frame = ttk.Frame(log_frame, padding="5")
        inner_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        inner_frame.columnconfigure(0, weight=1)
        inner_frame.rowconfigure(0, weight=1)

        self.log_text = scrolledtext.ScrolledText(inner_frame, height=12, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        return log_frame

    def set_status_label(self, label):
        """设置状态标签"""
        self.status_label = label

    def update_status(self, message: str) -> None:
        """
        线程安全的状态更新

        Args:
            message: 状态消息
        """
        if self.status_label:
            if threading.get_ident() == self._main_thread_id:
                self.status_label.config(text=message)
            else:
                if self.root:
                    self.root.after(0, lambda: self.status_label.config(text=message))

    def log_message(self, message: str) -> None:
        """
        线程安全的日志记录

        Args:
            message: 日志消息
        """
        with self._log_lock:
            try:
                if self.log_queue.full():
                    try:
                        self.log_queue.get_nowait()
                    except queue.Empty:
                        pass
                self.log_queue.put(message)
            except Exception:
                pass

    def check_queue(self, callback: Optional[Callable] = None) -> None:
        """线程安全的队列检查和显示"""
        if self._stop_event.is_set():
            return

        try:
            messages = []
            processed_count = 0

            while processed_count < 100:
                try:
                    message = self.log_queue.get_nowait()
                    messages.append(message)
                    processed_count += 1
                except queue.Empty:
                    break

            if messages:
                if callback:
                    callback(messages)
                elif self.root:
                    self.root.after(0, lambda: self._update_log_display(messages))

        except Exception:
            pass
        finally:
            if not self._stop_event.is_set():
                interval = 100  # 默认检查间隔
                self.root.after(interval, self.check_queue) if self.root else None

    def _update_log_display(self, messages) -> None:
        """在主线程中更新日志显示"""
        import tkinter as tk

        if not self.log_text:
            return

        for message in messages:
            self.log_text.insert(tk.END, message + "\n")
            self.log_lines_count += 1

            if self.log_lines_count > self.max_log_lines:
                self.log_text.delete(1.0, f"{self.log_lines_count - self.max_log_lines}.0")
                self.log_lines_count = self.max_log_lines

        self.log_text.see(tk.END)

    def clear_log(self) -> None:
        """清除日志"""
        if self.log_text:
            self.log_text.delete(1.0, "end")
            self.log_lines_count = 0
            self.update_status("日志已清除")

    def stop(self) -> None:
        """停止日志管理器"""
        self._stop_event.set()

    def restart(self) -> None:
        """重启日志管理器"""
        self._stop_event.clear()
        self.check_queue()


class ConversionLogger:
    """转换过程日志记录器

    业务目标: 专门记录转换过程的日志
    设计原则: 提供结构化的日志接口
    """

    def __init__(self, log_manager: LogManager):
        """
        初始化转换日志记录器

        Args:
            log_manager: 日志管理器
        """
        self.log_manager = log_manager
        self.separator = "=" * 50

    def start_logging(self, config: Any) -> None:
        """
        开始记录转换过程日志

        Args:
            config: 配置对象
        """
        self.log_manager.log_message(self.separator)
        self.log_manager.log_message("开始PDF转IIIF转换...")
        self.log_manager.log_message(f"PDF文件: {config.pdf_path.get()}")
        self.log_manager.log_message(f"输出目录: {config.output_dir.get()}")
        self.log_manager.log_message(f"基础URI: {config.base_uri.get()}")
        self.log_manager.log_message(f"图像URI: {config.base_image_uri.get()}")
        self.log_manager.log_message(f"瓦片大小: {config.tile_size.get()}px")
        self.log_manager.log_message(f"API版本: {config.api_version.get()}")

    def log_message(self, message: str) -> None:
        """
        记录日志消息

        Args:
            message: 日志消息
        """
        self.log_manager.log_message(message)

    def log_completion(self, images_count: int, output_dir: str) -> None:
        """
        记录完成信息

        Args:
            images_count: 图像数量
            output_dir: 输出目录
        """
        from pathlib import Path
        self.log_manager.log_message("转换完成!")
        self.log_manager.log_message(f"输出文件位于: {Path(output_dir).absolute()}")
        self.log_manager.log_message(self.separator)

    def log_error(self, error: Exception) -> None:
        """
        记录错误信息

        Args:
            error: 异常对象
        """
        error_msg = f"错误: {str(error)}"
        self.log_manager.log_message(error_msg)
        self.log_manager.log_message(self.separator)

    def redirect_stdout(self):
        """重定向标准输出到日志"""
        import sys
        from .redirector import StdoutRedirector

        original_stdout = sys.stdout
        sys.stdout = StdoutRedirector(self.log_manager.log_message)
        return original_stdout
