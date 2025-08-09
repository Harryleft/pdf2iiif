# -*- coding: utf-8 -*-
import tkinter as tk


class MenuBuilder:
    """菜单构建器：负责创建菜单栏与快捷键绑定"""
    def __init__(self, root, actions):
        self.root = root
        self.actions = actions  # 期望包含 browse_pdf/reset/export/import/show_about/quit

    def build(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开PDF...", command=self.actions.browse_pdf, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")

        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="重置设置", command=self.actions.reset_settings)
        tools_menu.add_command(label="导出设置", command=self.actions.export_settings)
        tools_menu.add_command(label="导入设置", command=self.actions.import_settings)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.actions.show_about)

        # 快捷键
        self.root.bind('<Control-o>', lambda e: self.actions.browse_pdf())
        self.root.bind('<Control-q>', lambda e: self.root.quit())

        return menubar
