# -*- coding: utf-8 -*-
from src.ui.data_service import DialogService


class SettingsIO:
    """设置导入/导出服务：封装文件对话框与消息提示"""
    def __init__(self, config, dialog: DialogService):
        self.config = config
        self.dialog = dialog

    def export_settings(self):
        filename = self.dialog.ask_save_file(title="导出设置", defaultextension=".txt",
                                             filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")])
        if filename:
            try:
                self.config.export_to_file(filename)
                self.dialog.alert_info("成功", "设置已导出")
            except Exception as e:
                self.dialog.alert_error("错误", f"导出设置失败: {e}")

    def import_settings(self):
        filename = self.dialog.ask_open_file(title="导入设置",
                                             filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")])
        if filename:
            try:
                self.config.import_from_file(filename)
                self.dialog.alert_info("成功", "设置已导入")
            except Exception as e:
                self.dialog.alert_error("错误", f"导入设置失败: {e}")
