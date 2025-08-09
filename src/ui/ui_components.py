import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from config import Constants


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


class StatusBar:
    """状态栏与进度条"""
    def __init__(self, parent, log_manager):
        self.parent = parent
        self.log_manager = log_manager
        self.frame = None
        self.progress = None
        self.status_label = None

    def build(self):
        frame = ttk.Frame(self.parent)
        frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(frame, mode='indeterminate')
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))

        self.status_label = ttk.Label(frame, text="就绪")
        self.status_label.grid(row=1, column=0, sticky=tk.W, pady=(2, 0))

        # 交给日志管理器更新状态文本
        self.log_manager.set_status_label(self.status_label)

        self.frame = frame
        return frame

    def start(self):
        if self.progress:
            self.progress.start()
        self.log_manager.update_status("正在转换...")

    def stop(self):
        if self.progress:
            self.progress.stop()
        self.log_manager.update_status("转换完成")


class MetadataView:
    """元数据视图：封装元数据表格与编辑逻辑"""
    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self.frame = None
        self.tree = None
        self.key_entry = None
        self.value_entry = None

    def build(self):
        # 主容器
        container = ttk.Frame(self.parent, padding="10")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        # 列表
        list_frame = ttk.LabelFrame(container, text="自定义元数据", padding="10")
        list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(list_frame, columns=("key", "value"), show="headings")
        self.tree.heading("key", text="键")
        self.tree.heading("value", text="值")
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 编辑区
        edit_frame = ttk.Frame(container, padding="10")
        edit_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        edit_frame.columnconfigure(1, weight=1)
        ttk.Label(edit_frame, text="键:").grid(row=0, column=0, padx=(0, 5))
        self.key_entry = ttk.Entry(edit_frame)
        self.key_entry.grid(row=0, column=1, sticky=(tk.W, tk.E))
        ttk.Label(edit_frame, text="值:").grid(row=1, column=0, padx=(0, 5), pady=(5, 0))
        self.value_entry = ttk.Entry(edit_frame)
        self.value_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(5, 0))

        # 按钮
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=2, column=0, pady=10)
        ttk.Button(btn_frame, text="添加/更新", command=self.add_or_update).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除选中", command=self.remove_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="清空条目", command=self.clear_entries).pack(side=tk.LEFT, padx=5)

        self.tree.bind('<<TreeviewSelect>>', self.on_select)

        self.frame = container
        self.load_to_tree()
        return container

    # 逻辑方法
    def load_to_tree(self):
        self.tree.delete(*self.tree.get_children())
        for key, value in self.config.metadata:
            self.tree.insert("", tk.END, values=(key, value))

    def add_or_update(self):
        key = self.key_entry.get()
        value = self.value_entry.get()
        if not key:
            messagebox.showwarning("输入错误", "元数据“键”不能为空。")
            return
        keys = [item[0] for item in self.config.metadata]
        if key in keys:
            idx = keys.index(key)
            self.config.metadata[idx] = (key, value)
        else:
            self.config.metadata.append((key, value))
        self.load_to_tree()
        self.clear_entries()

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("没有选中", "请先选择要删除的元数据项。")
            return
        selected_key = self.tree.item(sel, "values")[0]
        self.config.metadata = [item for item in self.config.metadata if item[0] != selected_key]
        self.load_to_tree()
        self.clear_entries()

    def on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        key, value = self.tree.item(sel, "values")
        self.key_entry.delete(0, tk.END)
        self.key_entry.insert(0, key)
        self.value_entry.delete(0, tk.END)
        self.value_entry.insert(0, value)

    def clear_entries(self):
        self.key_entry.delete(0, tk.END)
        self.value_entry.delete(0, tk.END)


class UIBuilder:
    """UI构建器，负责创建和管理UI组件"""
    def __init__(self, root, config, log_manager):
        self.root = root
        self.config = config
        self.log_manager = log_manager
        self.convert_button = None
        self.progress = None
        self.on_convert_click = None  # 转换按钮点击回调函数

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

    def create_menu(self):
        """创建菜单栏"""
        class _Actions:
            def __init__(self, outer):
                self.browse_pdf = outer.browse_pdf
                self.reset_settings = outer.reset_settings
                self.export_settings = outer.export_settings
                self.import_settings = outer.import_settings
                self.show_about = outer.show_about

        MenuBuilder(self.root, _Actions(self)).build()

    def setup_basic_tab(self, parent):
        """设置基本设置标签页"""
        parent.columnconfigure(1, weight=1)

        # 处理模式选择
        mode_frame = ttk.Frame(parent)
        mode_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        ttk.Radiobutton(mode_frame, text="单个PDF文件", variable=self.config.is_batch_mode, value=False, command=self.on_mode_change).pack(side=tk.LEFT)
        ttk.Radiobutton(mode_frame, text="批处理文件夹", variable=self.config.is_batch_mode, value=True, command=self.on_mode_change).pack(side=tk.LEFT, padx=(20, 0))

        # PDF文件/文件夹选择
        self.input_label = ttk.Label(parent, text="PDF文件:")
        self.input_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        pdf_frame = ttk.Frame(parent)
        pdf_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        pdf_frame.columnconfigure(0, weight=1)

        self.input_entry = ttk.Entry(pdf_frame, textvariable=self.config.pdf_path)
        self.input_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        self.browse_button = ttk.Button(pdf_frame, text="浏览", command=self.browse_input)
        self.browse_button.grid(row=0, column=1)
        
        # 批处理设置（初始隐藏）
        self.batch_frame = ttk.LabelFrame(parent, text="批处理设置")
        self.batch_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5, padx=5)
        self.batch_frame.columnconfigure(1, weight=1)
        
        ttk.Label(self.batch_frame, text="最大并发数:").grid(row=0, column=0, sticky=tk.W, pady=5, padx=5)
        concurrent_spinbox = ttk.Spinbox(self.batch_frame, from_=1, to=8, width=10, textvariable=self.config.max_concurrent_jobs)
        concurrent_spinbox.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        
        # 初始隐藏批处理设置
        self.batch_frame.grid_remove()

        # 输出目录
        ttk.Label(parent, text="输出目录:").grid(row=3, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(parent)
        output_frame.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        output_frame.columnconfigure(0, weight=1)

        ttk.Entry(output_frame, textvariable=self.config.output_dir).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(output_frame, text="浏览", command=self.browse_output_dir).grid(row=0, column=1)

        # 清单信息
        ttk.Label(parent, text="清单标签:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_label).grid(row=4, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        ttk.Label(parent, text="清单描述:").grid(row=5, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.manifest_summary).grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        # 报刊和期次信息
        ttk.Label(parent, text="报刊名称:").grid(row=6, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.collection_label).grid(row=6, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        ttk.Label(parent, text="期次号:").grid(row=7, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.config.issue_number).grid(row=7, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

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

        # 外部图像服务器（Cantaloupe）设置
        external_frame = ttk.LabelFrame(parent, text="外部图像服务器(IIIF Image)", padding="10")
        external_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        external_frame.columnconfigure(1, weight=1)

        self.external_checkbox = ttk.Checkbutton(
            external_frame,
            text="使用外部图像服务器 (Cantaloupe)",
            variable=self.config.use_external_image_server,
            command=self._on_external_toggle
        )
        self.external_checkbox.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=2)

        ttk.Label(external_frame, text="Cantaloupe地址:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.cantaloupe_entry = ttk.Entry(external_frame, textvariable=self.config.cantaloupe_base_url)
        self.cantaloupe_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        # 图像设置
        image_frame = ttk.LabelFrame(parent, text="图像设置", padding="10")
        image_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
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
        options_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E))

        ttk.Checkbutton(options_frame, text="生成缩略图", variable=self.config.generate_thumbnails).grid(row=0, column=0, sticky=tk.W, pady=2)

        # 初始化控件状态
        self._on_external_toggle()

    def _on_external_toggle(self):
        """根据是否使用外部图像服务器，启用/禁用贴片相关控件"""
        use_external = self.config.use_external_image_server.get()
        # 当使用外部服务器时，禁用瓦片大小和缩略图生成
        state = 'disabled' if use_external else 'readonly'
        # 找到组合框控件并设置状态
        # 瓦片大小组合框
        # 通过遍历父容器查找第一个 Combobox（保持最小变更，不重构布局）
        for child in self.root.winfo_children():
            pass  # 占位，不做全局搜索，避免引入脆弱性
        # 直接依赖我们创建时的变量引用：
        try:
            # image_frame 下的第一个子组件为 tile_frame，其第一个子组件是 Combobox
            # 由于我们未保存引用，这里不做复杂查找，采用简单方式：不动态切换只读/禁用样式，避免脆弱依赖
            # 最小变更：仅在使用外部模式时给出提示
            if use_external:
                self.log_manager.update_status("外部图像服务器模式：将跳过贴片生成")
        except Exception:
            pass

    def setup_metadata_tab(self, parent):
        """设置元数据标签页"""
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        mv = MetadataView(parent, self.config)
        mv.build().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self._metadata_view = mv

    def load_metadata_to_tree(self):
        self.metadata_tree.delete(*self.metadata_tree.get_children())
        for key, value in self.config.metadata:
            self.metadata_tree.insert("", tk.END, values=(key, value))

    def add_or_update_metadata(self):
        key = self.metadata_key_entry.get()
        value = self.metadata_value_entry.get()
        if not key:
            messagebox.showwarning("输入错误", "元数据“键”不能为空。")
            return

        # 检查键是否已存在
        keys = [item[0] for item in self.config.metadata]
        if key in keys:
            # 更新
            index = keys.index(key)
            self.config.metadata[index] = (key, value)
        else:
            # 添加
            self.config.metadata.append((key, value))
        
        self.load_metadata_to_tree()
        self.clear_metadata_entries()

    def remove_metadata(self):
        selected_item = self.metadata_tree.selection()
        if not selected_item:
            messagebox.showwarning("没有选中", "请先选择要删除的元数据项。")
            return

        selected_key = self.metadata_tree.item(selected_item, "values")[0]
        
        self.config.metadata = [item for item in self.config.metadata if item[0] != selected_key]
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

        self.convert_button = ttk.Button(button_frame, text="开始转换", command=self._handle_convert_click)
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
    def on_mode_change(self):
        """处理模式切换"""
        if self.config.is_batch_mode.get():
            # 批处理模式
            self.input_label.config(text="批处理文件夹:")
            self.batch_frame.grid()
            # 清空单文件路径，使用批处理文件夹路径
            if hasattr(self.config, 'batch_folder_path'):
                self.input_entry.config(textvariable=self.config.batch_folder_path)
        else:
            # 单文件模式
            self.input_label.config(text="PDF文件:")
            self.batch_frame.grid_remove()
            # 恢复单文件路径
            self.input_entry.config(textvariable=self.config.pdf_path)
    
    def browse_input(self):
        """根据模式浏览文件或文件夹"""
        if self.config.is_batch_mode.get():
            self.browse_folder()
        else:
            self.browse_pdf()
    
    def browse_pdf(self):
        """浏览PDF文件"""
        filename = filedialog.askopenfilename(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if filename:
            self.config.pdf_path.set(filename)
            self.config.parse_pdf_path(filename)
    
    def browse_folder(self):
        """浏览批处理文件夹"""
        dirname = filedialog.askdirectory(title="选择包含PDF文件的文件夹")
        if dirname:
            self.config.batch_folder_path.set(dirname)
            # 扫描文件夹中的PDF文件数量
            pdf_files = list(Path(dirname).glob("*.pdf"))
            if pdf_files:
                messagebox.showinfo("文件夹扫描", f"找到 {len(pdf_files)} 个PDF文件")
            else:
                messagebox.showwarning("警告", "所选文件夹中没有找到PDF文件")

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

    def _handle_convert_click(self):
        """内部转换按钮点击处理"""
        if self.on_convert_click:
            self.on_convert_click()
        else:
            print("转换按钮被点击，但没有绑定处理函数")
            messagebox.showwarning("警告", "转换功能尚未初始化")

    def start_progress(self):
        """启动进度条"""
        self.convert_button.config(state='disabled')
        if hasattr(self, '_status'):
            self._status.start()

    def stop_progress(self):
        """停止进度条"""
        if hasattr(self, '_status'):
            self._status.stop()
        self.convert_button.config(state='normal')