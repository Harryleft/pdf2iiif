import tkinter as tk
from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class PathConfig:

    IIIF_DIR_NAME = "iiif"
    IMAGES_DIR_NAME = "images"
    RAW_IMAGES_DIR_NAME = "raw_images"
    COLLECTION_FILENAME = "collection.json"
    MANIFEST_FILENAME = "manifest.json"
    DEFAULT_OUTPUT_DIR = str(PROJECT_ROOT / "output")


class IIIFConfig:
    # IIIF Presentation API 版本
    API_VERSION = "3.0"

    # 默认语言
    LANGUAGE = "zh"

    # 默认权限/许可信息
    LICENSE = "http://rightsstatements.org/vocab/CNE/1.0/"

    # 图像服务类型和级别
    IMAGE_SERVICE_TYPE = "ImageService3"
    IMAGE_SERVICE_LEVEL = "level0"

    # 默认的Manifest标签和摘要
    DEFAULT_MANIFEST_LABEL = "PDF转换的IIIF清单"
    DEFAULT_MANIFEST_SUMMARY = "由PDF生成的IIIF清单"

    # 提供者信息
    REQUIRED_STATEMENT = {
        "label": {"zh-CN": ["提供者"]},
        "value": {"zh-CN": ["本资源来自韬奋纪念馆，本清单由【不知道起什么名字】团队整理，供上海图书馆开放数据竞赛研究与展示使用。"]}
    }
  
    PROVIDER = {
        "id": "https://zoutaofen.com",
        "type": "Agent",
        "label": {"zh-CN": ["韬奋纪念馆"]}
    }

    SEE_ALSO = [
        {
            "id": "https://www.zoutaofen.com/resource/show/101.html",
            "type": "Dataset",
            "label": {"zh-CN": ["韬奋纪念馆中的主要刊物"]},
            "format": "text/html"
        }
    ]
    
    # 阅读行为
    BEHAVIOR = ["paged"]
    
    # 阅读方向
    VIEWING_DIRECTION = "left-to-right"

    # IIIFStatic 生成器额外生成的缩略图尺寸
    THUMBNAIL_EXTRAS = [
        '/full/90,/0/default.jpg',
        '/full/200,/0/default.jpg',
        '/full/max/0/default.jpg'
    ]


class Constants:
    """存储应用程序中使用的常量"""
    # UI相关常量
    WINDOW_TITLE = "PDF转IIIF工具 v 0.1"
    WINDOW_WIDTH = 900
    WINDOW_HEIGHT = 700
    MIN_WINDOW_WIDTH = 800
    MIN_WINDOW_HEIGHT = 600
    
    # 日志相关常量
    LOG_CHECK_INTERVAL = 100  # 毫秒
    LOG_SEPARATOR = "=" * 50
    
    # 默认值
    DEFAULT_TILE_SIZE = 512
    
    # 应用信息
    VERSION = "0.1"
    AUTHOR = "PDF2IIIF Team"
    COPYRIGHT = "Copyright © 2024 PDF2IIIF Team. All rights reserved."
    DEFAULT_API_VERSION = "3"

    
    # 环境相关配置 - 通过环境变量区分开发和部署环境
    @staticmethod
    def get_base_uri():
        """根据环境变量获取基础URI"""
        env = os.getenv('IIIF_ENV', 'development')  # 默认为生产环境
        if env.lower() == 'development':
            return f"http://localhost:8000/{PathConfig.IIIF_DIR_NAME}"
        else:
            return f"https://harryleft.github.io/{PathConfig.IIIF_DIR_NAME}"


    
    # 保持向后兼容的默认值
    DEFAULT_BASE_URI = get_base_uri.__func__()
    DEFAULT_MANIFEST_LABEL = IIIFConfig.DEFAULT_MANIFEST_LABEL
    DEFAULT_MANIFEST_SUMMARY = IIIFConfig.DEFAULT_MANIFEST_SUMMARY
    
    # 图像处理相关
    TILE_SIZE_OPTIONS = [256, 512, 1024]
    API_VERSION_OPTIONS = ["2", "3"]
    
    # IIIF配置字典
    IIIF_CONFIG = {
        # 语言配置
        "language": "zh-CN",
        
        # 权限配置
        "rights": "http://rightsstatements.org/vocab/NoC-CR/1.0/",
        
        # 图像服务配置
        "image_service_type": "ImageService3",
        "image_service_level": "level0",
        
        # IIIF上下文配置
        "presentation_context": "https://iiif.io/api/presentation/3/context.json",
        "image_context": "https://iiif.io/api/image/3/context.json"
    }
    
    # 关于信息
    ABOUT_VERSION = "0.1"
    ABOUT_TEXT = """PDF转IIIF工具 v{version}

这是一个将PDF文件转换为IIIF格式的工具。

功能:
• 从PDF提取图像
• 生成IIIF清单文件
• 创建图像瓦片金字塔
• 支持自定义配置

开发者: GitHub Copilot
"""


class AppConfig:
    """应用程序配置类，负责管理所有配置项"""
    def __init__(self):
        # 初始化变量
        self.pdf_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=PathConfig.DEFAULT_OUTPUT_DIR)
        self.base_uri = tk.StringVar(value=Constants.get_base_uri())
        self.base_image_uri = tk.StringVar(value=Constants.get_base_uri())
        self.manifest_label = tk.StringVar(value=Constants.DEFAULT_MANIFEST_LABEL)
        self.manifest_summary = tk.StringVar(value=Constants.DEFAULT_MANIFEST_SUMMARY)
        self.collection_label = tk.StringVar()
        self.issue_number = tk.StringVar()
        self.metadata = []
        self.tile_size = tk.IntVar(value=Constants.DEFAULT_TILE_SIZE)
        self.api_version = tk.StringVar(value=Constants.DEFAULT_API_VERSION)
        self.generate_thumbnails = tk.BooleanVar(value=True)
        
        # 外部图像服务器（如 Cantaloupe）相关
        self.use_external_image_server = tk.BooleanVar(value=False)
        self.cantaloupe_base_url = tk.StringVar(
            value=os.environ.get("CANTALOUPE_BASE_URL", "http://localhost:8182")
        )
        
        # 批处理相关配置
        self.is_batch_mode = tk.BooleanVar(value=False)  # 是否为批处理模式
        self.batch_folder_path = tk.StringVar()  # 批处理文件夹路径
        self.max_concurrent_jobs = tk.IntVar(value=2)  # 最大并发任务数
        
        # 添加默认元数据
        self.add_default_metadata()

    def validate_all(self):
        """验证所有配置项的有效性"""
        errors = []
        
        # 验证瓦片大小
        try:
            self.validate_tile_size(self.tile_size.get())
        except ValueError as e:
            errors.append(f"瓦片大小: {e}")
        
        # 验证API版本
        try:
            self.validate_api_version(self.api_version.get())
        except ValueError as e:
            errors.append(f"API版本: {e}")
        
        # 验证并发任务数
        try:
            self.validate_concurrent_jobs(self.max_concurrent_jobs.get())
        except ValueError as e:
            errors.append(f"并发任务数: {e}")
        
        # 验证URI
        try:
            self.validate_uri(self.base_uri.get())
        except ValueError as e:
            errors.append(f"基础URI: {e}")
        
        try:
            self.validate_uri(self.base_image_uri.get())
        except ValueError as e:
            errors.append(f"基础图像URI: {e}")
        
        # 验证外部服务器配置
        if self.use_external_image_server.get():
            try:
                self.validate_cantaloupe_url(self.cantaloupe_base_url.get())
            except ValueError as e:
                errors.append(f"Cantaloupe URL: {e}")
        
        # 验证路径
        try:
            if self.output_dir.get():
                self.validate_output_dir(self.output_dir.get())
        except ValueError as e:
            errors.append(f"输出目录: {e}")
        
        return errors

    @staticmethod
    def validate_tile_size(tile_size):
        """验证瓦片大小"""
        valid_sizes = [256, 512, 1024]
        if tile_size not in valid_sizes:
            raise ValueError(f"瓦片大小必须是 {valid_sizes} 之一，当前值: {tile_size}")
        return True

    @staticmethod
    def validate_api_version(api_version):
        """验证API版本"""
        valid_versions = ["2", "3"]
        if api_version not in valid_versions:
            raise ValueError(f"API版本必须是 {valid_versions} 之一，当前值: {api_version}")
        return True

    @staticmethod
    def validate_concurrent_jobs(concurrent_jobs):
        """验证并发任务数"""
        import os
        cpu_count = os.cpu_count() or 2
        max_safe = max(1, min(cpu_count - 1, 8))  # 最多8个，至少1个
        
        if not isinstance(concurrent_jobs, int) or concurrent_jobs < 1:
            raise ValueError(f"并发任务数必须是正整数，当前值: {concurrent_jobs}")
        
        if concurrent_jobs > max_safe:
            raise ValueError(f"并发任务数不能超过 {max_safe}（基于CPU核心数），当前值: {concurrent_jobs}")
        
        return True

    @staticmethod
    def validate_uri(uri):
        """验证URI格式"""
        if not uri or not isinstance(uri, str):
            raise ValueError("URI不能为空")
        
        from urllib.parse import urlparse
        try:
            result = urlparse(uri)
            if not all([result.scheme, result.netloc]):
                raise ValueError("URI必须包含协议和域名")
            
            if result.scheme not in ['http', 'https']:
                raise ValueError("URI协议必须是 http 或 https")
                
        except Exception as e:
            raise ValueError(f"URI格式无效: {e}")
        
        return True

    @staticmethod
    def validate_cantaloupe_url(url):
        """验证Cantaloupe URL"""
        AppConfig.validate_uri(url)
        
        # 额外检查Cantaloupe特定的路径
        from urllib.parse import urlparse
        result = urlparse(url)
        
        # 检查是否包含IIIF路径
        if 'iiif' not in result.path.lower():
            raise ValueError("Cantaloupe URL应包含IIIF路径")
        
        return True

    @staticmethod
    def validate_output_dir(output_dir):
        """验证输出目录"""
        if not output_dir:
            raise ValueError("输出目录不能为空")
        
        try:
            path = Path(output_dir)
            
            # 检查路径长度
            if len(str(path)) > 260:  # Windows路径长度限制
                raise ValueError("输出路径过长")
            
            # 检查是否为绝对路径
            if not path.is_absolute():
                raise ValueError("输出目录必须是绝对路径")
            
            # 检查父目录是否存在
            if path.parent.exists() and not os.access(path.parent, os.W_OK):
                raise ValueError("输出目录父目录没有写入权限")
            
        except Exception as e:
            raise ValueError(f"输出目录验证失败: {e}")
        
        return True

    def reset_to_defaults(self):
        """重置设置到默认值"""
        self.pdf_path.set("")
        self.output_dir.set(Constants.DEFAULT_OUTPUT_DIR)
        self.base_uri.set(Constants.get_base_uri())
        self.base_image_uri.set(Constants.get_base_uri())
        self.manifest_label.set(Constants.DEFAULT_MANIFEST_LABEL)
        self.manifest_summary.set(Constants.DEFAULT_MANIFEST_SUMMARY)
        self.collection_label.set("")
        self.issue_number.set("")
        self.metadata = []
        self.tile_size.set(Constants.DEFAULT_TILE_SIZE)
        self.api_version.set(Constants.DEFAULT_API_VERSION)
        self.generate_thumbnails.set(True)
        self.use_external_image_server.set(False)
        self.cantaloupe_base_url.set(os.environ.get("CANTALOUPE_BASE_URL", "http://localhost:8182"))
        
        # 重置批处理配置
        self.is_batch_mode.set(False)
        self.batch_folder_path.set("")
        self.max_concurrent_jobs.set(2)
        
        # 添加默认元数据
        self.add_default_metadata()

    def export_to_file(self, filename):
        """导出设置到文件"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"pdf_path={self.pdf_path.get()}\n")
            f.write(f"output_dir={self.output_dir.get()}\n")
            f.write(f"base_uri={self.base_uri.get()}\n")
            f.write(f"base_image_uri={self.base_image_uri.get()}\n")
            f.write(f"manifest_label={self.manifest_label.get()}\n")
            f.write(f"manifest_summary={self.manifest_summary.get()}\n")
            f.write(f"collection_label={self.collection_label.get()}\n")
            f.write(f"issue_number={self.issue_number.get()}\n")
            # 元数据需要特殊处理进行序列化
            metadata_str = ";".join([f"{k}:{v}" for k, v in self.metadata])
            f.write(f"metadata={metadata_str}\n")
            f.write(f"tile_size={self.tile_size.get()}\n")
            f.write(f"api_version={self.api_version.get()}\n")
            f.write(f"generate_thumbnails={self.generate_thumbnails.get()}\n")
            f.write(f"use_external_image_server={self.use_external_image_server.get()}\n")
            f.write(f"cantaloupe_base_url={self.cantaloupe_base_url.get()}\n")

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
                    elif key == 'collection_label':
                        self.collection_label.set(value)
                    elif key == 'issue_number':
                        self.issue_number.set(value)
                    elif key == 'metadata':
                        # 从字符串反序列化元数据
                        if value:
                            self.metadata = [tuple(item.split(':', 1)) for item in value.split(';')]
                        else:
                            self.metadata = []
                    elif key == 'tile_size':
                        self.tile_size.set(int(value))
                    elif key == 'api_version':
                        self.api_version.set(value)
                    elif key == 'generate_thumbnails':
                        self.generate_thumbnails.set(value.lower() == 'true')
                    elif key == 'use_external_image_server':
                        self.use_external_image_server.set(value.lower() == 'true')
                    elif key == 'cantaloupe_base_url':
                        self.cantaloupe_base_url.set(value)

    def parse_pdf_path(self, pdf_path):
        """从PDF路径中解析报刊名称和期次号"""
        try:
            path = Path(pdf_path)
            self.issue_number.set(path.stem)  # 文件名作为期次号
            self.collection_label.set(path.parent.name)  # 父目录作为报刊名称
            self.update_manifest_label_from_pdf()
            self.add_default_metadata()
        except Exception as e:
            print(f"解析PDF路径时出错: {e}")

    def add_default_metadata(self):
        """添加默认元数据"""
        # 避免重复添加
        if not any(item[0] == '来源' for item in self.metadata):
            self.metadata.append(('来源', '韬奋纪念馆'))

    def update_manifest_label_from_pdf(self):
        """根据解析出的信息更新清单标签"""
        collection = self.collection_label.get()
        issue = self.issue_number.get()
        if collection and issue:
            self.manifest_label.set(f"{collection} - {issue}")

    def get_settings_preview(self):
        """获取设置预览文本"""
        return f"""当前设置预览:

PDF文件: {self.pdf_path.get() or '未选择'}
输出目录: {self.output_dir.get()}
清单标签: {self.manifest_label.get()}
清单描述: {self.manifest_summary.get()}
报刊名称: {self.collection_label.get() or '未填写'}
期次号: {self.issue_number.get() or '未填写'}
基础URI: {self.base_uri.get()}
图像URI: {self.base_image_uri.get()}
瓦片大小: {self.tile_size.get()}px
API版本: {self.api_version.get()}
生成缩略图: {'是' if self.generate_thumbnails.get() else '否'}
外部图像服务器: {'是' if self.use_external_image_server.get() else '否'}
Cantaloupe地址: {self.cantaloupe_base_url.get()}"""

    def open_output_folder(self):
        """打开输出文件夹"""
        output_path = Path(self.output_dir.get())
        if output_path.exists():
            os.startfile(str(output_path.absolute()))
            return True
        return False
