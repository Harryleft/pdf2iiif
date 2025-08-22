# -*- coding: utf-8 -*-
from tkinter import filedialog, messagebox


class DialogService:
    """对话框服务：封装文件/目录选择与消息提示，便于替换与测试"""

    def __init__(self, root):
        self.root = root

    def ask_open_file(self, **kwargs):
        return filedialog.askopenfilename(**kwargs)

    def ask_open_dir(self, **kwargs):
        return filedialog.askdirectory(**kwargs)

    def ask_save_file(self, **kwargs):
        return filedialog.asksaveasfilename(**kwargs)

    def alert_info(self, title, message):
        messagebox.showinfo(title, message)

    def alert_warn(self, title, message):
        messagebox.showwarning(title, message)

    def alert_error(self, title, message):
        messagebox.showerror(title, message)

    def confirm_yesno(self, title, message):
        return messagebox.askyesno(title, message)
