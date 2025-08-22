# -*- coding: utf-8 -*-
import tkinter as tk
from typing import Any, Protocol


class MenuActions(Protocol):
    """菜单动作接口协议"""
    
    def browse_pdf(self) -> None:
        """浏览PDF文件"""
        ...
    
    def reset_settings(self) -> None:
        """重置设置"""
        ...
    
    def export_settings(self) -> None:
        """导出设置"""
        ...
    
    def import_settings(self) -> None:
        """导入设置"""
        ...
    
    def show_about(self) -> None:
        """显示关于"""
        ...


class MenuBuilder:
    """菜单构建器：负责创建菜单栏与快捷键绑定"""
    
    def __init__(self, root: tk.Tk, actions: MenuActions) -> None:
        """初始化菜单构建器
        
        Args:
            root: 主窗口实例
            actions: 菜单动作实例，必须实现 MenuActions 协议
        """
        self.root = root
        self.actions = actions

    def build(self) -> tk.Menu:
        """构建菜单栏并绑定快捷键
        
        Returns:
            构建完成的菜单栏实例
        """
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开PDF...", command=self.actions.browse_pdf, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")

        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="重置设置", command=self.actions.reset_settings)
        tools_menu.add_command(label="导出设置", command=self.actions.export_settings)
        tools_menu.add_command(label="导入设置", command=self.actions.import_settings)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.actions.show_about)

        # 绑定快捷键
        self.root.bind('<Control-o>', lambda e: self.actions.browse_pdf())
        self.root.bind('<Control-q>', lambda e: self.root.quit())

        return menubar
