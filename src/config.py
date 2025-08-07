import tkinter as tk
from pathlib import Path
import os


class AppConfig:
    """应用程序配置类，负责管理所有配置项"""
    def __init__(self):
        # 初始化变量
        self.pdf_path = tk.StringVar()
        self.output_dir = tk.StringVar(value="output")
        self.base_uri = tk.StringVar(value="http://localhost:8000")
        self.base_image_uri = tk.StringVar(value="http://localhost:8000/images")
        self.manifest_label = tk.StringVar(value="PDF转换的IIIF清单")
        self.manifest_summary = tk.StringVar(value="由PDF生成的IIIF清单")
        self.tile_size = tk.IntVar(value=512)
        self.api_version = tk.StringVar(value="3")
        self.generate_thumbnails = tk.BooleanVar(value=True)

    def reset_to_defaults(self):
        """重置设置到默认值"""
        self.pdf_path.set("")
        self.output_dir.set("output")
        self.base_uri.set("http://localhost:8000")
        self.base_image_uri.set("http://localhost:8000/images")
        self.manifest_label.set("PDF转换的IIIF清单")
        self.manifest_summary.set("由PDF生成的IIIF清单")
        self.tile_size.set(512)
        self.api_version.set("3")
        self.generate_thumbnails.set(True)

    def export_to_file(self, filename):
        """导出设置到文件"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"pdf_path={self.pdf_path.get()}\n")
            f.write(f"output_dir={self.output_dir.get()}\n")
            f.write(f"base_uri={self.base_uri.get()}\n")
            f.write(f"base_image_uri={self.base_image_uri.get()}\n")
            f.write(f"manifest_label={self.manifest_label.get()}\n")
            f.write(f"manifest_summary={self.manifest_summary.get()}\n")
            f.write(f"tile_size={self.tile_size.get()}\n")
            f.write(f"api_version={self.api_version.get()}\n")
            f.write(f"generate_thumbnails={self.generate_thumbnails.get()}\n")

    def import_from_file(self, filename):
        """从文件导入设置"""
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                if '=' in line:
                    key, value = line.strip().split('=', 1)
                    if key == 'pdf_path':
                        self.pdf_path.set(value)
                    elif key == 'output_dir':
                        self.output_dir.set(value)
                    elif key == 'base_uri':
                        self.base_uri.set(value)
                    elif key == 'base_image_uri':
                        self.base_image_uri.set(value)
                    elif key == 'manifest_label':
                        self.manifest_label.set(value)
                    elif key == 'manifest_summary':
                        self.manifest_summary.set(value)
                    elif key == 'tile_size':
                        self.tile_size.set(int(value))
                    elif key == 'api_version':
                        self.api_version.set(value)
                    elif key == 'generate_thumbnails':
                        self.generate_thumbnails.set(value.lower() == 'true')

    def update_manifest_label_from_pdf(self, pdf_filename):
        """根据PDF文件名更新清单标签"""
        if not self.manifest_label.get() or self.manifest_label.get() == "PDF转换的IIIF清单":
            file_name = Path(pdf_filename).stem
            self.manifest_label.set(f"{file_name} - IIIF清单")

    def get_settings_preview(self):
        """获取设置预览文本"""
        return f"""当前设置预览:

PDF文件: {self.pdf_path.get() or '未选择'}
输出目录: {self.output_dir.get()}
清单标签: {self.manifest_label.get()}
清单描述: {self.manifest_summary.get()}
基础URI: {self.base_uri.get()}
图像URI: {self.base_image_uri.get()}
瓦片大小: {self.tile_size.get()}px
API版本: {self.api_version.get()}
生成缩略图: {'是' if self.generate_thumbnails.get() else '否'}"""

    def open_output_folder(self):
        """打开输出文件夹"""
        output_path = Path(self.output_dir.get())
        if output_path.exists():
            os.startfile(str(output_path.absolute()))
            return True
        return False