# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk

from src.config import Constants


class AdvancedSettingsView:
    """高级设置：URI、外部图像服务器与图像参数"""
    def __init__(self, parent, config, log_manager):
        self.parent = parent
        self.config = config
        self.log_manager = log_manager

    def build(self):
        parent = self.parent
        parent.columnconfigure(1, weight=1)

        uri_frame = ttk.LabelFrame(parent, text="URI设置", padding="10")
        uri_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        uri_frame.columnconfigure(1, weight=1)
        ttk.Label(uri_frame, text="基础URI:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.config.base_uri).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)
        ttk.Label(uri_frame, text="图像URI:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.config.base_image_uri).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        external_frame = ttk.LabelFrame(parent, text="外部图像服务器(IIIF Image)", padding="10")
        external_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        external_frame.columnconfigure(1, weight=1)
        cb = ttk.Checkbutton(
            external_frame,
            text="使用外部图像服务器 (Cantaloupe)",
            variable=self.config.use_external_image_server,
            command=self.on_external_toggle
        )
        cb.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)
        ttk.Label(external_frame, text="Cantaloupe地址:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(external_frame, textvariable=self.config.cantaloupe_base_url).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        image_frame = ttk.LabelFrame(parent, text="图像设置", padding="10")
        image_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        image_frame.columnconfigure(1, weight=1)
        ttk.Label(image_frame, text="瓦片大小:").grid(row=0, column=0, sticky=tk.W, pady=2)
        tile_frame = ttk.Frame(image_frame)
        tile_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)
        ttk.Combobox(tile_frame, values=Constants.TILE_SIZE_OPTIONS, textvariable=self.config.tile_size, width=10, state="readonly").pack(side=tk.LEFT)
        ttk.Label(tile_frame, text="像素").pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(image_frame, text="API版本:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Combobox(image_frame, values=Constants.API_VERSION_OPTIONS, textvariable=self.config.api_version, width=10, state="readonly").grid(row=1, column=1, sticky=tk.W, pady=2)

        options_frame = ttk.LabelFrame(parent, text="其他选项", padding="10")
        options_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E))
        ttk.Checkbutton(options_frame, text="生成缩略图", variable=self.config.generate_thumbnails).grid(row=0, column=0, sticky=tk.W, pady=2)

        # 初始状态提示
        self.on_external_toggle()
        return parent

    def on_external_toggle(self):
        if self.config.use_external_image_server.get():
            self.log_manager.update_status("外部图像服务器模式：将跳过贴片生成")
