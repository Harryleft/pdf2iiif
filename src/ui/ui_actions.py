import tkinter as tk
from tkinter import ttk, messagebox
import os
import json
from pathlib import Path
from datetime import datetime

from src.config import Constants, PathConfig


class UIActions:
    """UI动作处理类，负责处理各种用户交互动作"""
    
    def __init__(self, root, config, log_manager, dialog_service, settings_io):
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.dialog = dialog_service
        self.settings_io = settings_io
    
    def browse_pdf(self):
        """浏览并选择PDF文件"""
        filename = self.dialog.ask_open_file(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if filename:
            # 验证文件
            if not filename.lower().endswith('.pdf'):
                self.dialog.alert_warn("警告", "请选择PDF文件")
                return
                
            if not os.path.exists(filename):
                self.dialog.alert_warn("警告", "文件不存在")
                return
                
            file_size = os.path.getsize(filename)
            if file_size > 500 * 1024 * 1024:  # 500MB限制
                self.dialog.alert_warn("警告", "文件过大，请选择小于500MB的PDF文件")
                return
            
            self.config.pdf_path.set(filename)
            self.config.parse_pdf_path(filename)
    
    def reset_settings(self):
        """重置所有设置到默认值"""
        result = self.dialog.ask_yes_no(
            "确认重置", 
            "确定要重置所有设置到默认值吗？此操作不可撤销。"
        )
        if result:
            self.config.reset_to_defaults()
            self.dialog.alert_info("成功", "设置已重置到默认值")
    
    def export_settings(self):
        """导出设置到文件"""
        filename = self.dialog.ask_save_file(
            title="导出设置",
            defaultextension=".conf",
            filetypes=[("配置文件", "*.conf"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                self.settings_io.export_to_file(filename)
                self.dialog.alert_info("成功", f"设置已导出到: {filename}")
            except Exception as e:
                self.dialog.alert_error("错误", f"导出设置失败: {e}")
    
    def import_settings(self):
        """从文件导入设置"""
        filename = self.dialog.ask_open_file(
            title="导入设置",
            filetypes=[("配置文件", "*.conf"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                # 验证配置文件
                if os.path.getsize(filename) > 1024 * 1024:  # 1MB限制
                    self.dialog.alert_warn("警告", "配置文件过大")
                    return
                
                self.settings_io.import_from_file(filename)
                self.dialog.alert_info("成功", f"设置已从文件导入: {filename}")
            except Exception as e:
                self.dialog.alert_error("错误", f"导入设置失败: {e}")
    
    def show_about(self):
        """显示关于对话框"""
        about_text = f"""PDF转IIIF转换工具

版本: {Constants.VERSION}
开发者: {Constants.AUTHOR}

功能特性:
• 支持PDF到IIIF格式转换
• 批量处理多个PDF文件
• 自定义瓦片大小和API版本
• 支持外部图像服务器
• 完整的元数据管理

技术栈:
• Python + Tkinter
• PyMuPDF (PDF处理)
• IIIF Prezi3 (IIIF生成)
• IIIF Static (瓦片生成)

{Constants.COPYRIGHT}"""
        
        self.dialog.show_info("关于", about_text)
    
    def open_output_folder(self):
        """打开输出文件夹"""
        output_dir = self.config.output_dir.get()
        if not output_dir:
            self.dialog.alert_warn("警告", "请先设置输出目录")
            return
        
        try:
            path = Path(output_dir)
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
            
            # 使用系统默认方式打开文件夹
            if os.name == 'nt':  # Windows
                os.startfile(path)
            elif os.name == 'posix':  # macOS/Linux
                import subprocess
                if 'darwin' in os.uname().sysname.lower():  # macOS
                    subprocess.run(['open', str(path)])
                else:  # Linux
                    subprocess.run(['xdg-open', str(path)])
        except Exception as e:
            self.dialog.alert_error("错误", f"无法打开输出文件夹: {e}")
    
    def preview_settings(self):
        """预览当前设置"""
        try:
            # 验证配置
            config_errors = self.config.validate_all()
            if config_errors:
                error_text = "配置验证发现问题:\n\n" + "\n".join(f"• {error}" for error in config_errors)
                self.dialog.alert_warn("配置问题", error_text)
                return
            
            # 生成设置预览
            preview_text = f"""当前设置预览

基本设置:
• PDF文件: {self.config.pdf_path.get() or '未选择'}
• 输出目录: {self.config.output_dir.get()}
• 报刊名称: {self.config.collection_label.get() or '未设置'}
• 期次号: {self.config.issue_number.get() or '未设置'}

IIIF设置:
• 基础URI: {self.config.base_uri.get()}
• 图像URI: {self.config.base_image_uri.get()}
• 瓦片大小: {self.config.tile_size.get()}px
• API版本: {self.config.api_version.get()}
• 生成缩略图: {'是' if self.config.generate_thumbnails.get() else '否'}

高级设置:
• 外部图像服务器: {'是' if self.config.use_external_image_server.get() else '否'}
"""
            
            if self.config.use_external_image_server.get():
                preview_text += f"• Cantaloupe URL: {self.config.cantaloupe_base_url.get()}\n"
            
            preview_text += f"""• 批处理模式: {'是' if self.config.is_batch_mode.get() else '否'}
• 并发任务数: {self.config.max_concurrent_jobs.get()}

元数据项: {len(self.config.metadata)} 个
"""
            
            self.dialog.show_info("设置预览", preview_text)
            
        except Exception as e:
            self.dialog.alert_error("错误", f"生成设置预览失败: {e}")
    
    def clear_log(self):
        """清除日志"""
        result = self.dialog.ask_yes_no("确认清除", "确定要清除所有日志吗？")
        if result:
            self.log_manager.clear_log()
    
    def save_log(self):
        """保存日志到文件"""
        filename = self.dialog.ask_save_file(
            title="保存日志",
            defaultextension=f"pdf2iiif_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                # 获取日志内容
                log_content = self.log_manager.log_text.get(1.0, tk.END)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(log_content)
                self.dialog.alert_info("成功", f"日志已保存到: {filename}")
            except Exception as e:
                self.dialog.alert_error("错误", f"保存日志失败: {e}")
    
    def check_updates(self):
        """检查更新"""
        self.dialog.show_info("检查更新", "当前版本为最新版本。\n\n如需获取最新版本，请访问项目主页。")
    
    def show_help(self):
        """显示帮助信息"""
        help_text = """PDF转IIIF转换工具 - 使用帮助

快速开始:
1. 选择PDF文件或批处理文件夹
2. 配置输出目录和基本参数
3. 设置元数据信息（可选）
4. 点击"开始转换"按钮

基本设置:
• PDF文件: 选择要转换的PDF文件
• 输出目录: 设置IIIF文件输出位置
• 报刊名称: 设置报刊的名称
• 期次号: 设置具体的期次号

高级设置:
• 瓦片大小: 建议使用512px或1024px
• API版本: 建议使用版本3
• 外部服务器: 如需使用Cantaloupe等服务器

批处理:
• 选择包含PDF文件的文件夹
• 系统会自动跳过已处理的文件
• 支持并发处理提高效率

注意事项:
• 确保有足够的磁盘空间
• 大文件处理可能需要较长时间
• 建议定期备份重要数据

如需更多帮助，请参考文档或联系技术支持。"""
        
        self.dialog.show_info("使用帮助", help_text)