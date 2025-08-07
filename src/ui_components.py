import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from config import Constants


class UIBuilder:
    """UI构建器，负责创建和管理UI组件"""
    def __init__(self, root, config, log_manager):
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.convert_button = None
        self.progress = None

    def setup_main_window(self):
        """设置主窗口"""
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

        # 进度条和状态
        status_frame = self.create_status_frame(main_frame)
        status_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        # 日志显示区域
        log_frame = self.log_manager.setup_log_area(main_frame)
        log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10, padx=0)
        main_frame.rowconfigure(3, weight=1)

        # 设置窗口居中
        self.center_window()

    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开PDF...", command=self.browse_pdf, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")

        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="重置设置", command=self.reset_settings)
        tools_menu.add_command(label="导出设置", command=self.export_settings)
        tools_menu.add_command(label="导入设置", command=self.import_settings)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.show_about)

        # 绑定快捷键
        self.root.bind('<Control-o>', lambda e: self.browse_pdf())
        self.root.bind('<Control-q>', lambda e: self.root.quit())

    def setup_basic_tab(self, parent):
        """设置基本设置标签页"""
        parent.columnconfigure(1, weight=1)

        # PDF文件选择
        ttk.Label(parent, text="PDF文件:").grid(row=0, column=0, sticky=tk.W, pady=5)
        pdf_frame = ttk.Frame(parent)
        pdf_frame.grid(row=0, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        pdf_frame.columnconfigure(0, weight=1)

        ttk.Entry(pdf_frame, textvariable=self.config.pdf_path).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(pdf_frame, text="浏览", command=self.browse_pdf).grid(row=0, column=1)

        # 输出目录
        ttk.Label(parent, text="输出目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(parent)
        output_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        output_frame.columnconfigure(0, weight=1)

        ttk.Entry(output_frame, textvariable=self.config.output_dir).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(output_frame, text="浏览", command=self.browse_output_dir).grid(row=0, column=1)

        # 清单信息
        ttk.Label(parent, text="清单标签:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_label).grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        ttk.Label(parent, text="清单描述:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_summary).grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        # 报刊和期次信息
        ttk.Label(parent, text="报刊名称:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.collection_label).grid(row=4, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        ttk.Label(parent, text="期次号:").grid(row=5, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.issue_number).grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

    def setup_advanced_tab(self, parent):
        """设置高级设置标签页"""
        parent.columnconfigure(1, weight=1)

        # URI设置
        uri_frame = ttk.LabelFrame(parent, text="URI设置", padding="10")
        uri_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        uri_frame.columnconfigure(1, weight=1)

        ttk.Label(uri_frame, text="基础URI:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.config.base_uri).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        ttk.Label(uri_frame, text="图像URI:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.config.base_image_uri).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        # 图像设置
        image_frame = ttk.LabelFrame(parent, text="图像设置", padding="10")
        image_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        image_frame.columnconfigure(1, weight=1)

        ttk.Label(image_frame, text="瓦片大小:").grid(row=0, column=0, sticky=tk.W, pady=2)
        tile_frame = ttk.Frame(image_frame)
        tile_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Combobox(tile_frame, values=Constants.TILE_SIZE_OPTIONS, textvariable=self.config.tile_size, width=10, state="readonly").pack(side=tk.LEFT)
        ttk.Label(tile_frame, text="像素").pack(side=tk.LEFT, padx=(5, 0))

        ttk.Label(image_frame, text="API版本:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Combobox(image_frame, values=Constants.API_VERSION_OPTIONS, textvariable=self.config.api_version, width=10, state="readonly").grid(row=1, column=1, sticky=tk.W, pady=2)

        # 其他选项
        options_frame = ttk.LabelFrame(parent, text="其他选项", padding="10")
        options_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))

        ttk.Checkbutton(options_frame, text="生成缩略图", variable=self.config.generate_thumbnails).grid(row=0, column=0, sticky=tk.W, pady=2)

    def setup_metadata_tab(self, parent):
        """设置元数据标签页"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        # 元数据列表
        metadata_list_frame = ttk.LabelFrame(parent, text="自定义元数据", padding="10")
        metadata_list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        metadata_list_frame.columnconfigure(0, weight=1)
        metadata_list_frame.rowconfigure(0, weight=1)

        self.metadata_tree = ttk.Treeview(metadata_list_frame, columns=("key", "value"), show="headings")
        self.metadata_tree.heading("key", text="键")
        self.metadata_tree.heading("value", text="值")
        self.metadata_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 滚动条
        scrollbar = ttk.Scrollbar(metadata_list_frame, orient=tk.VERTICAL, command=self.metadata_tree.yview)
        self.metadata_tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 编辑区域
        edit_frame = ttk.Frame(parent, padding="10")
        edit_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        edit_frame.columnconfigure(1, weight=1)

        ttk.Label(edit_frame, text="键:").grid(row=0, column=0, padx=(0, 5))
        self.metadata_key_entry = ttk.Entry(edit_frame)
        self.metadata_key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))

        ttk.Label(edit_frame, text="值:").grid(row=1, column=0, padx=(0, 5), pady=(5,0))
        self.metadata_value_entry = ttk.Entry(edit_frame)
        self.metadata_value_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5,0))

        # 按钮
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=2, column=0, pady=10)

        ttk.Button(button_frame, text="添加/更新", command=self.add_or_update_metadata).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除选中", command=self.remove_metadata).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清空条目", command=self.clear_metadata_entries).pack(side=tk.LEFT, padx=5)

        # 绑定选择事件
        self.metadata_tree.bind('<<TreeviewSelect>>', self.on_metadata_select)

        # 加载现有元数据
        self.load_metadata_to_tree()

    def load_metadata_to_tree(self):
        self.metadata_tree.delete(*self.metadata_tree.get_children())
        for key, value in self.config.metadata.get():
            self.metadata_tree.insert("", tk.END, values=(key, value))

    def add_or_update_metadata(self):
        key = self.metadata_key_entry.get()
        value = self.metadata_value_entry.get()
        if not key:
            messagebox.showwarning("输入错误", "元数据"键"不能为空。")
            return

        current_metadata = self.config.metadata.get()
        # 检查键是否已存在
        keys = [item[0] for item in current_metadata]
        if key in keys:
            # 更新
            index = keys.index(key)
            current_metadata[index] = (key, value)
        else:
            # 添加
            current_metadata.append((key, value))
        
        self.config.metadata.set(current_metadata)
        self.load_metadata_to_tree()
        self.clear_metadata_entries()

    def remove_metadata(self):
        selected_item = self.metadata_tree.selection()
        if not selected_item:
            messagebox.showwarning("没有选中", "请先选择要删除的元数据项。")
            return

        current_metadata = self.config.metadata.get()
        selected_key = self.metadata_tree.item(selected_item, "values")[0]
        
        new_metadata = [item for item in current_metadata if item[0] != selected_key]
        self.config.metadata.set(new_metadata)
        self.load_metadata_to_tree()
        self.clear_metadata_entries()

    def on_metadata_select(self, event):
        selected_item = self.metadata_tree.selection()
        if not selected_item:
            return
        
        key, value = self.metadata_tree.item(selected_item, "values")
        self.metadata_key_entry.delete(0, tk.END)
        self.metadata_key_entry.insert(0, key)
        self.metadata_value_entry.delete(0, tk.END)
        self.metadata_value_entry.insert(0, value)

    def clear_metadata_entries(self):
        self.metadata_key_entry.delete(0, tk.END)
        self.metadata_value_entry.delete(0, tk.END)

    def create_button_frame(self, parent):
        """创建按钮区域"""
        button_frame = ttk.Frame(parent)

        self.convert_button = ttk.Button(button_frame, text="开始转换", command=self.on_convert_click)
        self.convert_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="打开输出文件夹", command=self.open_output_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="预览设置", command=self.preview_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清除日志", command=self.log_manager.clear_log).pack(side=tk.LEFT, padx=5)

        return button_frame

    def create_status_frame(self, parent):
        """创建状态区域"""
        status_frame = ttk.Frame(parent)
        status_frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))

        status_label = ttk.Label(status_frame, text="就绪")
        status_label.grid(row=1, column=0, sticky=tk.W, pady=(2, 0))

        # 设置状态标签到日志管理器
        self.log_manager.set_status_label(status_label)

        return status_frame

    def center_window(self):
        """设置窗口居中"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    # 事件处理方法
    def browse_pdf(self):
        """浏览PDF文件"""
        filename = filedialog.askopenfilename(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if filename:
            self.config.pdf_path.set(filename)
            self.config.update_manifest_label_from_pdf(filename)

    def browse_output_dir(self):
        """浏览输出目录"""
        dirname = filedialog.askdirectory(title="选择输出目录")
        if dirname:
            self.config.output_dir.set(dirname)

    def preview_settings(self):
        """预览当前设置"""
        messagebox.showinfo("设置预览", self.config.get_settings_preview())

    def reset_settings(self):
        """重置设置到默认值"""
        if messagebox.askyesno("确认重置", "确定要重置所有设置到默认值吗？"):
            self.config.reset_to_defaults()

    def export_settings(self):
        """导出设置到文件"""
        filename = filedialog.asksaveasfilename(
            title="导出设置",
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                self.config.export_to_file(filename)
                messagebox.showinfo("成功", "设置已导出")
            except Exception as e:
                messagebox.showerror("错误", f"导出设置失败: {e}")

    def import_settings(self):
        """从文件导入设置"""
        filename = filedialog.askopenfilename(
            title="导入设置",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if filename:
            try:
                self.config.import_from_file(filename)
                messagebox.showinfo("成功", "设置已导入")
            except Exception as e:
                messagebox.showerror("错误", f"导入设置失败: {e}")

    def show_about(self):
        """显示关于对话框"""
        about_text = Constants.ABOUT_TEXT.format(version=Constants.ABOUT_VERSION)
        messagebox.showinfo("关于", about_text)

    def open_output_folder(self):
        """打开输出文件夹"""
        if not self.config.open_output_folder():
            messagebox.showwarning("警告", "输出文件夹不存在")

    def on_convert_click(self):
        """转换按钮点击事件，由外部处理器实现"""
        # 这个方法将在应用程序中被覆盖
        print("转换按钮被点击，但没有绑定处理函数")
        pass

    def start_progress(self):
        """启动进度条"""
        self.convert_button.config(state='disabled')
        self.progress.start()
        self.log_manager.update_status("正在转换...")

    def stop_progress(self):
        """停止进度条"""
        self.progress.stop()
        self.convert_button.config(state='normal')
        self.log_manager.update_status("转换完成")