# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk


class StatusBar:
    """状态栏与进度条"""
    def __init__(self, parent, log_manager):
        self.parent = parent
        self.log_manager = log_manager
        self.frame = None
        self.progress = None
        self.status_label = None

    def build(self):
        frame = ttk.Frame(self.parent)
        frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(frame, mode='indeterminate')
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))

        self.status_label = ttk.Label(frame, text="就绪")
        self.status_label.grid(row=1, column=0, sticky=tk.W, pady=(2, 0))

        # 交给日志管理器更新状态文本
        self.log_manager.set_status_label(self.status_label)

        self.frame = frame
        return frame

    def start(self):
        if self.progress:
            self.progress.start()
        self.log_manager.update_status("正在转换...")

    def stop(self):
        if self.progress:
            self.progress.stop()
        self.log_manager.update_status("转换完成")
