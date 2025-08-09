# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk

from src.ui.data_service import DialogService


class BasicSettingsView:
    """基本设置视图：单/批切换、路径选择、输出目录、清单信息等"""
    def __init__(self, parent, config, dialog: DialogService):
        self.parent = parent
        self.config = config
        self.dialog = dialog
        # 控件句柄
        self.input_label = None
        self.input_entry = None
        self.batch_frame = None

    def build(self):
        parent = self.parent
        parent.columnconfigure(1, weight=1)

        mode_frame = ttk.Frame(parent)
        mode_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        ttk.Radiobutton(mode_frame, text="单个PDF文件", variable=self.config.is_batch_mode, value=False, command=self.on_mode_change).pack(side=tk.LEFT)
        ttk.Radiobutton(mode_frame, text="批处理文件夹", variable=self.config.is_batch_mode, value=True, command=self.on_mode_change).pack(side=tk.LEFT, padx=(20, 0))

        self.input_label = ttk.Label(parent, text="PDF文件:")
        self.input_label.grid(row=1, column=0, sticky=tk.W, pady=5)

        pdf_frame = ttk.Frame(parent)
        pdf_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        pdf_frame.columnconfigure(0, weight=1)

        self.input_entry = ttk.Entry(pdf_frame, textvariable=self.config.pdf_path)
        self.input_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(pdf_frame, text="浏览", command=self.browse_input).grid(row=0, column=1)

        self.batch_frame = ttk.LabelFrame(parent, text="批处理设置")
        self.batch_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5, padx=5)
        self.batch_frame.columnconfigure(1, weight=1)
        ttk.Label(self.batch_frame, text="最大并发数:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=5)
        ttk.Spinbox(self.batch_frame, from_=1, to=8, width=10, textvariable=self.config.max_concurrent_jobs).grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        self.batch_frame.grid_remove()

        ttk.Label(parent, text="输出目录:").grid(row=3, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(parent)
        output_frame.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        output_frame.columnconfigure(0, weight=1)
        ttk.Entry(output_frame, textvariable=self.config.output_dir).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(output_frame, text="浏览", command=self.browse_output_dir).grid(row=0, column=1)

        ttk.Label(parent, text="清单标签:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_label).grid(row=4, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Label(parent, text="清单描述:").grid(row=5, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_summary).grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Label(parent, text="报刊名称:").grid(row=6, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.collection_label).grid(row=6, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Label(parent, text="期次号:").grid(row=7, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.issue_number).grid(row=7, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        return parent

    # 行为
    def on_mode_change(self):
        if self.config.is_batch_mode.get():
            self.input_label.config(text="批处理文件夹:")
            self.batch_frame.grid()
            if hasattr(self.config, 'batch_folder_path'):
                self.input_entry.config(textvariable=self.config.batch_folder_path)
        else:
            self.input_label.config(text="PDF文件:")
            self.batch_frame.grid_remove()
            self.input_entry.config(textvariable=self.config.pdf_path)

    def browse_input(self):
        if self.config.is_batch_mode.get():
            self.browse_folder()
        else:
            self.browse_pdf()

    def browse_pdf(self):
        filename = self.dialog.ask_open_file(title="选择PDF文件", filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")])
        if filename:
            self.config.pdf_path.set(filename)
            self.config.parse_pdf_path(filename)

    def browse_folder(self):
        dirname = self.dialog.ask_open_dir(title="选择包含PDF文件的文件夹")
        if dirname:
            self.config.batch_folder_path.set(dirname)
            from pathlib import Path as _Path
            pdf_files = list(_Path(dirname).glob("*.pdf"))
            if pdf_files:
                self.dialog.alert_info("文件夹扫描", f"找到 {len(pdf_files)} 个PDF文件")
            else:
                self.dialog.alert_warn("警告", "所选文件夹中没有找到PDF文件")

    def browse_output_dir(self):
        dirname = self.dialog.ask_open_dir(title="选择输出目录")
        if dirname:
            self.config.output_dir.set(dirname)
