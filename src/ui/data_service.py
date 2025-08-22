# -*- coding: utf-8 -*-
from tkinter import filedialog, messagebox
from typing import Optional, Any


class DialogService:
    """对话框服务：封装文件/目录选择与消息提示，便于替换与测试"""

    def __init__(self, root: Any) -> None:
        """初始化对话框服务
        
        Args:
            root: 主窗口实例
        """
        self.root = root

    def ask_open_file(self, **kwargs) -> Optional[str]:
        """打开文件选择对话框
        
        Args:
            **kwargs: 传递给 filedialog.askopenfilename 的参数
            
        Returns:
            选择的文件路径，或 None（用户取消）
        """
        return filedialog.askopenfilename(**kwargs)

    def ask_open_dir(self, **kwargs) -> Optional[str]:
        """打开目录选择对话框
        
        Args:
            **kwargs: 传递给 filedialog.askdirectory 的参数
            
        Returns:
            选择的目录路径，或 None（用户取消）
        """
        return filedialog.askdirectory(**kwargs)

    def ask_save_file(self, **kwargs) -> Optional[str]:
        """打开保存文件对话框
        
        Args:
            **kwargs: 传递给 filedialog.asksaveasfilename 的参数
            
        Returns:
            选择的保存路径，或 None（用户取消）
        """
        return filedialog.asksaveasfilename(**kwargs)

    def alert_info(self, title: str, message: str) -> None:
        """显示信息对话框
        
        Args:
            title: 对话框标题
            message: 显示消息
        """
        messagebox.showinfo(title, message)

    def alert_warn(self, title: str, message: str) -> None:
        """显示警告对话框
        
        Args:
            title: 对话框标题
            message: 显示消息
        """
        messagebox.showwarning(title, message)

    def alert_error(self, title: str, message: str) -> None:
        """显示错误对话框
        
        Args:
            title: 对话框标题
            message: 显示消息
        """
        messagebox.showerror(title, message)

    def confirm_yesno(self, title: str, message: str) -> bool:
        """显示确认对话框
        
        Args:
            title: 对话框标题
            message: 显示消息
            
        Returns:
            True（用户确认）或 False（用户取消）
        """
        return messagebox.askyesno(title, message)
