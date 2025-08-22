import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable, Any

from src.config import Constants
from src.ui.basic_settings import BasicSettingsView
from src.ui.data_service import DialogService
from src.ui.menu_builder import MenuBuilder
from src.ui.setting_io import SettingsIO
from src.ui.status_bar import StatusBar
from src.ui.advanced_settings import AdvancedSettingsView
from src.ui.metadata import MetadataView
from src.ui.ui_actions import UIActions

class UIBuilder:
    """UI构建器，负责创建和管理UI组件"""
    
    def __init__(self, root: tk.Tk, config: Any, log_manager: Any) -> None:
        """初始化UI构建器
        
        Args:
            root: 主窗口实例
            config: 配置管理器实例
            log_manager: 日志管理器实例
        """
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.convert_button: Optional[ttk.Button] = None
        self.progress = None
        self.on_convert_click: Optional[Callable] = None
        
        # 单例注入：对话框与设置IO服务
        self.dialog = DialogService(self.root)
        self.settings_io = SettingsIO(self.config, self.dialog)
        
        # 集中动作管理
        self.actions = UIActions(self.root, self.config, self.log_manager, self.dialog, self.settings_io)
        
        # 视图组件
        self._basic_view: Optional[BasicSettingsView] = None
        self._advanced_view: Optional[AdvancedSettingsView] = None
        self._metadata_view: Optional[MetadataView] = None
        self._status: Optional[StatusBar] = None

    def setup_main_window(self) -> None:
        """设置主窗口并创建所有UI组件"""
        self.root.title(Constants.WINDOW_TITLE)
        self.root.geometry(f"{Constants.WINDOW_WIDTH}x{Constants.WINDOW_HEIGHT}")
        self.root.minsize(Constants.MIN_WINDOW_WIDTH, Constants.MIN_WINDOW_HEIGHT)

        # 设置样式
        style = ttk.Style()
        style.theme_use('clam')

        # 创建菜单栏
        self.create_menu()

        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # 创建笔记本控件用于分组
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        main_frame.rowconfigure(0, weight=1)

        # 基本设置标签页
        basic_frame = ttk.Frame(notebook, padding="10")
        notebook.add(basic_frame, text="基本设置")
        self.setup_basic_tab(basic_frame)

        # 元数据设置标签页
        metadata_frame = ttk.Frame(notebook, padding="10")
        notebook.add(metadata_frame, text="元数据")
        self.setup_metadata_tab(metadata_frame)

        # 高级设置标签页
        advanced_frame = ttk.Frame(notebook, padding="10")
        notebook.add(advanced_frame, text="高级设置")
        self.setup_advanced_tab(advanced_frame)

        # 按钮区域
        button_frame = self.create_button_frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=3, pady=10)

        # 进度条和状态（使用 StatusBar）
        status = StatusBar(main_frame, self.log_manager)
        status_frame = status.build()
        status_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        self._status = status

        # 日志显示区域
        log_frame = self.log_manager.setup_log_area(main_frame)
        log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10, padx=0)
        main_frame.rowconfigure(3, weight=1)

        # 设置窗口居中
        self.center_window()

    def create_menu(self) -> None:
        """创建菜单栏并绑定动作"""
        class _MenuActions:
            """菜单动作包装器，提供统一的菜单动作接口"""
            def __init__(self, outer: 'UIBuilder'):
                self.browse_pdf = outer.browse_pdf
                self.reset_settings = outer.actions.reset_settings
                self.export_settings = outer.actions.export_settings
                self.import_settings = outer.actions.import_settings
                self.show_about = outer.actions.show_about

        MenuBuilder(self.root, _MenuActions(self)).build()

    def setup_basic_tab(self, parent: ttk.Frame) -> None:
        """设置基本设置标签页（委托给 BasicSettingsView）"""
        view = BasicSettingsView(parent, self.config, self.dialog)
        view.build()
        self._basic_view = view

    def setup_advanced_tab(self, parent: ttk.Frame) -> None:
        """设置高级设置标签页（委托给 AdvancedSettingsView）"""
        view = AdvancedSettingsView(parent, self.config, self.log_manager)
        view.build()
        self._advanced_view = view

    # 代理旧接口到新视图
    def on_mode_change(self) -> None:
        """模式变更处理（代理到 BasicSettingsView）"""
        if hasattr(self, '_basic_view'):
            self._basic_view.on_mode_change()

    def browse_input(self) -> None:
        """浏览输入文件（代理到 BasicSettingsView）"""
        if hasattr(self, '_basic_view'):
            self._basic_view.browse_input()

    def browse_pdf(self) -> None:
        """浏览PDF文件（代理到 BasicSettingsView）"""
        if hasattr(self, '_basic_view'):
            self._basic_view.browse_pdf()

    def browse_folder(self) -> None:
        """浏览文件夹（代理到 BasicSettingsView）"""
        if hasattr(self, '_basic_view'):
            self._basic_view.browse_folder()

    def browse_output_dir(self) -> None:
        """浏览输出目录（代理到 BasicSettingsView）"""
        if hasattr(self, '_basic_view'):
            self._basic_view.browse_output_dir()

    def setup_metadata_tab(self, parent: ttk.Frame) -> None:
        """设置元数据标签页"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        mv = MetadataView(parent, self.config)
        mv.build().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self._metadata_view = mv

    # 兼容旧接口：由 MetadataView 接管，此处留空占位避免外部调用报错
    def load_metadata_to_tree(self) -> None:
        """兼容旧接口：由 MetadataView 接管"""
        pass
    def add_or_update_metadata(self) -> None:
        """兼容旧接口：由 MetadataView 接管"""
        pass
    def remove_metadata(self) -> None:
        """兼容旧接口：由 MetadataView 接管"""
        pass
    def on_metadata_select(self, _event: Any) -> None:
        """兼容旧接口：由 MetadataView 接管"""
        pass
    def clear_metadata_entries(self) -> None:
        """兼容旧接口：由 MetadataView 接管"""
        pass

    def create_button_frame(self, parent: ttk.Frame) -> ttk.Frame:
        """创建按钮区域"""
        button_frame = ttk.Frame(parent)

        self.convert_button = ttk.Button(button_frame, text="开始转换", command=self._handle_convert_click)
        self.convert_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="打开输出文件夹", command=self.actions.open_output_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="预览设置", command=self.actions.preview_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清除日志", command=self.log_manager.clear_log).pack(side=tk.LEFT, padx=5)

        return button_frame

    def create_status_frame(self, parent: ttk.Frame) -> ttk.Frame:
        """兼容旧接口：现已由 StatusBar 替代"""
        status = StatusBar(parent, self.log_manager)
        self._status = status
        return status.build()

    def center_window(self) -> None:
        """设置窗口居中"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

  
    def preview_settings(self) -> None:
        """预览当前设置"""
        self.dialog.alert_info("设置预览", self.config.get_settings_preview())

    def reset_settings(self) -> None:
        """重置设置到默认值"""
        if self.dialog.confirm_yesno("确认重置", "确定要重置所有设置到默认值吗？"):
            self.config.reset_to_defaults()

    def export_settings(self) -> None:
        """导出设置到文件"""
        self.settings_io.export_settings()

    def import_settings(self) -> None:
        """从文件导入设置"""
        self.settings_io.import_settings()

    def show_about(self) -> None:
        """显示关于对话框"""
        about_text = Constants.ABOUT_TEXT.format(version=Constants.ABOUT_VERSION)
        self.dialog.alert_info("关于", about_text)

    def open_output_folder(self) -> None:
        """打开输出文件夹"""
        if not self.config.open_output_folder():
            self.dialog.alert_warn("警告", "输出文件夹不存在")

    def _handle_convert_click(self) -> None:
        """内部转换按钮点击处理"""
        if self.on_convert_click:
            self.on_convert_click()
        else:
            print("转换按钮被点击，但没有绑定处理函数")
            messagebox.showwarning("警告", "转换功能尚未初始化")

    def start_progress(self) -> None:
        """启动进度条"""
        self.convert_button.config(state='disabled')
        if hasattr(self, '_status'):
            self._status.start()

    def stop_progress(self) -> None:
        """停止进度条"""
        if hasattr(self, '_status'):
            self._status.stop()
        self.convert_button.config(state='normal')
