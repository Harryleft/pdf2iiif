# -*- coding: utf-8 -*-
"""
主视图

实现主窗口的UI组件。
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Any, Callable


class MainView:
    """主视图 - MVP模式中的View

    业务目标: 提供用户界面，接收用户输入
    设计原则: 视图只负责显示，不包含业务逻辑
    """

    def __init__(self, root: tk.Tk, config: Any, log_manager: Any):
        """
        初始化主视图

        Args:
            root: Tkinter根窗口
            config: 配置对象
            log_manager: 日志管理器
        """
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.event_callbacks: dict = {}

        # UI组件
        self.progress_bar = None
        self.convert_button = None

    def setup_ui(self) -> None:
        """设置UI界面"""
        from ...core.config import Constants

        # 设置窗口
        self.root.title(Constants.WINDOW_TITLE)
        self.root.geometry(f"{Constants.WINDOW_WIDTH}x{Constants.WINDOW_HEIGHT}")
        self.root.minsize(Constants.MIN_WINDOW_WIDTH, Constants.MIN_WINDOW_HEIGHT)

        # 创建主框架
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 添加各个区域
        self._create_file_selection_area(main_frame)
        self._create_settings_area(main_frame)
        self._create_button_area(main_frame)
        self._create_log_area(main_frame)
        self._create_status_area(main_frame)

    def _create_file_selection_area(self, parent):
        """创建文件选择区域"""
        file_frame = tk.LabelFrame(parent, text="文件选择")
        file_frame.pack(fill=tk.X, pady=5)

        # PDF文件选择
        pdf_frame = tk.Frame(file_frame)
        pdf_frame.pack(fill=tk.X, padx=5, pady=5)

        tk.Label(pdf_frame, text="PDF文件:").pack(side=tk.LEFT)
        pdf_entry = tk.Entry(pdf_frame, textvariable=self.config.pdf_path)
        pdf_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(pdf_frame, text="浏览", command=self._browse_pdf).pack(side=tk.LEFT)

        # 批处理文件夹选择
        batch_frame = tk.Frame(file_frame)
        batch_frame.pack(fill=tk.X, padx=5, pady=5)

        self.batch_check = tk.Checkbutton(
            batch_frame,
            text="批处理模式",
            variable=self.config.is_batch_mode,
            command=self._on_batch_mode_toggle
        )
        self.batch_check.pack(side=tk.LEFT)

        folder_entry = tk.Entry(batch_frame, textvariable=self.config.batch_folder_path)
        folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(batch_frame, text="浏览", command=self._browse_folder).pack(side=tk.LEFT)

    def _create_settings_area(self, parent):
        """创建设置区域"""
        settings_frame = tk.LabelFrame(parent, text="设置")
        settings_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        # 基础设置
        self._create_basic_settings(settings_frame)

    def _create_basic_settings(self, parent):
        """创建基础设置"""
        from ...core.config import Constants

        basic_frame = tk.Frame(parent)
        basic_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 输出目录
        output_frame = tk.Frame(basic_frame)
        output_frame.pack(fill=tk.X, pady=2)
        tk.Label(output_frame, text="输出目录:").pack(side=tk.LEFT)
        tk.Entry(output_frame, textvariable=self.config.output_dir).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        tk.Button(output_frame, text="浏览", command=self._browse_output_dir).pack(side=tk.LEFT)

        # 清单标签
        label_frame = tk.Frame(basic_frame)
        label_frame.pack(fill=tk.X, pady=2)
        tk.Label(label_frame, text="清单标签:").pack(side=tk.LEFT)
        tk.Entry(label_frame, textvariable=self.config.manifest_label).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # 清单摘要
        summary_frame = tk.Frame(basic_frame)
        summary_frame.pack(fill=tk.X, pady=2)
        tk.Label(summary_frame, text="清单摘要:").pack(side=tk.LEFT)
        tk.Entry(summary_frame, textvariable=self.config.manifest_summary).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # 瓦片大小
        tile_frame = tk.Frame(basic_frame)
        tile_frame.pack(fill=tk.X, pady=2)
        tk.Label(tile_frame, text="瓦片大小:").pack(side=tk.LEFT)
        tile_combo = tk.OptionMenu(tile_frame, self.config.tile_size, *Constants.TILE_SIZE_OPTIONS)
        tile_combo.pack(side=tk.LEFT, padx=5)

    def _create_button_area(self, parent):
        """创建按钮区域"""
        button_frame = tk.Frame(parent)
        button_frame.pack(fill=tk.X, pady=5)

        self.convert_button = tk.Button(button_frame, text="开始转换", command=self._on_convert_click)
        self.convert_button.pack(side=tk.RIGHT, padx=5)

    def _create_log_area(self, parent):
        """创建日志区域"""
        self.log_manager.setup_log_area(parent)

    def _create_status_area(self, parent):
        """创建状态区域"""
        status_frame = tk.Frame(parent)
        status_frame.pack(fill=tk.X, pady=5)

        self.status_label = tk.Label(status_frame, text="就绪", relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.log_manager.set_status_label(self.status_label)

    def show_progress(self, show: bool) -> None:
        """显示/隐藏进度条"""
        if show:
            if self.progress_bar is None:
                from ...core.config import Constants
                self.progress_bar = ttk.Progressbar(
                    self.root,
                    mode='indeterminate',
                    maximum=100
                )
                self.progress_bar.pack(fill=tk.X, padx=10, pady=5)
            self.progress_bar.start(10)
            if self.convert_button:
                self.convert_button.config(state=tk.DISABLED)
        else:
            if self.progress_bar:
                self.progress_bar.stop()
                self.progress_bar.destroy()
                self.progress_bar = None
            if self.convert_button:
                self.convert_button.config(state=tk.NORMAL)

    def update_progress(self, progress: int) -> None:
        """更新进度条"""
        if self.progress_bar:
            if self.progress_bar['mode'] == 'indeterminate':
                self.progress_bar.config(mode='determinate')
            self.progress_bar['value'] = progress

    def show_error(self, message: str) -> None:
        """显示错误消息"""
        messagebox.showerror("错误", message)

    def show_info(self, message: str) -> None:
        """显示信息消息"""
        messagebox.showinfo("信息", message)

    def log_message(self, message: str) -> None:
        """记录日志消息"""
        self.log_manager.log_message(message)

    def get_setting_value(self, key: str) -> Any:
        """获取设置值"""
        return getattr(self.config, key, None)

    def set_setting_value(self, key: str, value: Any) -> None:
        """设置设置值"""
        if hasattr(self.config, key):
            attr = getattr(self.config, key)
            if hasattr(attr, 'set'):
                attr.set(value)
            else:
                setattr(self.config, key, value)

    def bind_event(self, event: str, callback: Callable) -> None:
        """绑定事件回调"""
        self.event_callbacks[event] = callback

    # 事件处理方法
    def _browse_pdf(self):
        """浏览PDF文件"""
        filename = filedialog.askopenfilename(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if filename:
            self.set_setting_value('pdf_path', filename)
            if 'file_selected' in self.event_callbacks:
                self.event_callbacks['file_selected'](filename)

    def _browse_folder(self):
        """浏览文件夹"""
        folder = filedialog.askdirectory(title="选择批处理文件夹")
        if folder:
            self.set_setting_value('batch_folder_path', folder)
            if 'folder_selected' in self.event_callbacks:
                self.event_callbacks['folder_selected'](folder)

    def _browse_output_dir(self):
        """浏览输出目录"""
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.set_setting_value('output_dir', folder)

    def _on_batch_mode_toggle(self):
        """批处理模式切换"""
        if 'settings_change' in self.event_callbacks:
            self.event_callbacks['settings_change']('is_batch_mode', self.config.is_batch_mode.get())

    def _on_convert_click(self):
        """转换按钮点击"""
        if 'convert' in self.event_callbacks:
            self.event_callbacks['convert']()
