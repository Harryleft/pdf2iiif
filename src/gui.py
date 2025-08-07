import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import sys
from pathlib import Path
import queue
import os

# 导入原有的功能函数
from main import extract_images_from_pdf, generate_iiif, ensure_dirs, update_output_paths


class PDF2IIIFGui:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF转IIIF工具 v 0.1")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        # 设置图标和样式
        style = ttk.Style()
        style.theme_use('clam')

        # 创建消息队列用于线程间通信
        self.log_queue = queue.Queue()

        # 初始化变量
        self.pdf_path = tk.StringVar()
        self.output_dir = tk.StringVar(value="./output")
        self.base_uri = tk.StringVar(value="http://localhost:8000")
        self.base_image_uri = tk.StringVar(value="http://localhost:8000/images")
        self.manifest_label = tk.StringVar(value="PDF转换的IIIF清单")
        self.manifest_summary = tk.StringVar(value="由PDF生成的IIIF清单")
        self.tile_size = tk.IntVar(value=512)
        self.api_version = tk.StringVar(value="3")
        self.generate_thumbnails = tk.BooleanVar(value=True)

        self.setup_ui()
        self.check_queue()

    def setup_ui(self):
        """设置用户界面"""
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

        # 高级设置标签页
        advanced_frame = ttk.Frame(notebook, padding="10")
        notebook.add(advanced_frame, text="高级设置")
        self.setup_advanced_tab(advanced_frame)

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=3, pady=10)

        self.convert_button = ttk.Button(button_frame, text="开始转换", command=self.start_conversion)
        self.convert_button.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="打开输出文件夹", command=self.open_output_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="预览设置", command=self.preview_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清除日志", command=self.clear_log).pack(side=tk.LEFT, padx=5)

        # 进度条和状态
        status_frame = ttk.Frame(main_frame)
        status_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        status_frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))

        self.status_label = ttk.Label(status_frame, text="就绪")
        self.status_label.grid(row=1, column=0, sticky=tk.W, pady=(2, 0))

        # 日志显示区域
        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="5")
        log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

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

        ttk.Entry(pdf_frame, textvariable=self.pdf_path).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(pdf_frame, text="浏览", command=self.browse_pdf).grid(row=0, column=1)

        # 输出目录
        ttk.Label(parent, text="输出目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        output_frame = ttk.Frame(parent)
        output_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        output_frame.columnconfigure(0, weight=1)

        ttk.Entry(output_frame, textvariable=self.output_dir).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(output_frame, text="浏览", command=self.browse_output_dir).grid(row=0, column=1)

        # 清单信息
        ttk.Label(parent, text="清单标签:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.manifest_label).grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

        ttk.Label(parent, text="清单描述:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(parent, textvariable=self.manifest_summary).grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))

    def setup_advanced_tab(self, parent):
        """设置高级设置标签页"""
        parent.columnconfigure(1, weight=1)

        # URI设置
        uri_frame = ttk.LabelFrame(parent, text="URI设置", padding="10")
        uri_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        uri_frame.columnconfigure(1, weight=1)

        ttk.Label(uri_frame, text="基础URI:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.base_uri).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        ttk.Label(uri_frame, text="图像URI:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(uri_frame, textvariable=self.base_image_uri).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=2)

        # 图像设置
        image_frame = ttk.LabelFrame(parent, text="图像设置", padding="10")
        image_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        image_frame.columnconfigure(1, weight=1)

        ttk.Label(image_frame, text="瓦片大小:").grid(row=0, column=0, sticky=tk.W, pady=2)
        tile_frame = ttk.Frame(image_frame)
        tile_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=2)

        ttk.Combobox(tile_frame, values=[256, 512, 1024], textvariable=self.tile_size, width=10, state="readonly").pack(side=tk.LEFT)
        ttk.Label(tile_frame, text="像素").pack(side=tk.LEFT, padx=(5, 0))

        ttk.Label(image_frame, text="API版本:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Combobox(image_frame, values=["2", "3"], textvariable=self.api_version, width=10, state="readonly").grid(row=1, column=1, sticky=tk.W, pady=2)

        # 其他选项
        options_frame = ttk.LabelFrame(parent, text="其他选项", padding="10")
        options_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))

        ttk.Checkbutton(options_frame, text="生成缩略图", variable=self.generate_thumbnails).grid(row=0, column=0, sticky=tk.W, pady=2)

    def browse_pdf(self):
        """浏览PDF文件"""
        filename = filedialog.askopenfilename(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if filename:
            self.pdf_path.set(filename)
            # 自动设置清单标签为文件名
            if not self.manifest_label.get() or self.manifest_label.get() == "PDF转换的IIIF清单":
                file_name = Path(filename).stem
                self.manifest_label.set(f"{file_name} - IIIF清单")

    def browse_output_dir(self):
        """浏览输出目录"""
        dirname = filedialog.askdirectory(title="选择输出目录")
        if dirname:
            self.output_dir.set(dirname)

    def preview_settings(self):
        """预览当前设置"""
        settings = f"""当前设置预览:

PDF文件: {self.pdf_path.get() or '未选择'}
输出目录: {self.output_dir.get()}
清单标签: {self.manifest_label.get()}
清单描述: {self.manifest_summary.get()}
基础URI: {self.base_uri.get()}
图像URI: {self.base_image_uri.get()}
瓦片大小: {self.tile_size.get()}px
API版本: {self.api_version.get()}
生成缩略图: {'是' if self.generate_thumbnails.get() else '否'}"""

        messagebox.showinfo("设置预览", settings)

    def reset_settings(self):
        """重置设置到默认值"""
        if messagebox.askyesno("确认重置", "确定要重置所有设置到默认值吗？"):
            self.pdf_path.set("")
            self.output_dir.set("./output")
            self.base_uri.set("http://localhost:8000")
            self.base_image_uri.set("http://localhost:8000/images")
            self.manifest_label.set("PDF转换的IIIF清单")
            self.manifest_summary.set("由PDF生成的IIIF清单")
            self.tile_size.set(512)
            self.api_version.set("3")
            self.generate_thumbnails.set(True)

    def export_settings(self):
        """导出设置到文件"""
        filename = filedialog.asksaveasfilename(
            title="导出设置",
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if filename:
            try:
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
                messagebox.showinfo("成功", "设置已导入")
            except Exception as e:
                messagebox.showerror("错误", f"导入设置失败: {e}")

    def show_about(self):
        """显示关于对话框"""
        about_text = """PDF转IIIF工具 v1.0

这是一个将PDF文件转换为IIIF格式的工具。

功能:
• 从PDF提取图像
• 生成IIIF清单文件
• 创建图像瓦片金字塔
• 支持自定义配置

开发者: GitHub Copilot
"""
        messagebox.showinfo("关于", about_text)

    def update_status(self, message):
        """更新状态标签"""
        self.status_label.config(text=message)

    def log_message(self, message):
        """添加日志消息到队列"""
        self.log_queue.put(message)

    def check_queue(self):
        """检查队列中的日志消息并显示"""
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, message + "\n")
                self.log_text.see(tk.END)
                self.root.update_idletasks()
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.check_queue)

    def clear_log(self):
        """清除日志"""
        self.log_text.delete(1.0, tk.END)
        self.update_status("日志已清除")

    def open_output_folder(self):
        """打开输出文件夹"""
        output_path = Path(self.output_dir.get())
        if output_path.exists():
            os.startfile(str(output_path.absolute()))
        else:
            messagebox.showwarning("警告", "输出文件夹不存在")

    def start_conversion(self):
        """开始转换过程"""
        if not self.pdf_path.get():
            messagebox.showerror("错误", "请先选择PDF文件")
            return

        if not Path(self.pdf_path.get()).exists():
            messagebox.showerror("错误", "选择的PDF文件不存在")
            return

        # 禁用转换按钮并启动进度条
        self.convert_button.config(state='disabled')
        self.progress.start()
        self.update_status("正在转换...")

        # 在新线程中执行转换
        thread = threading.Thread(target=self.conversion_thread)
        thread.daemon = True
        thread.start()

    def conversion_thread(self):
        """转换线程"""
        try:
            self.log_message("=" * 50)
            self.log_message("开始PDF转IIIF转换...")
            self.log_message(f"PDF文件: {self.pdf_path.get()}")
            self.log_message(f"输出目录: {self.output_dir.get()}")
            self.log_message(f"基础URI: {self.base_uri.get()}")
            self.log_message(f"图像URI: {self.base_image_uri.get()}")
            self.log_message(f"瓦片大小: {self.tile_size.get()}px")
            self.log_message(f"API版本: {self.api_version.get()}")

            # 更新输出路径
            update_output_paths(self.output_dir.get())

            # 确保输出目录存在
            self.log_message("创建输出目录...")
            ensure_dirs()

            # 提取图像
            self.log_message("从PDF提取图像...")

            # 重定向标准输出到日志
            original_stdout = sys.stdout
            sys.stdout = LogRedirector(self.log_message)

            try:
                images = extract_images_from_pdf(self.pdf_path.get())

                if not images:
                    self.log_message("警告: 没有从PDF中提取到图像")
                    self.root.after(0, lambda: messagebox.showwarning("警告", "没有从PDF中提取到图像"))
                    return

                self.log_message(f"成功提取 {len(images)} 个图像")

                # 生成IIIF，使用用户配置的参数
                self.log_message("生成IIIF清单和瓦片...")
                generate_iiif(
                    images=images,
                    pdf=self.pdf_path.get(),
                    manifest_label=self.manifest_label.get(),
                    manifest_summary=self.manifest_summary.get(),
                    base_uri=self.base_uri.get(),
                    base_image_uri=self.base_image_uri.get(),
                    tile_size=self.tile_size.get()
                )

                self.log_message("转换完成!")
                self.log_message(f"输出文件位于: {Path(self.output_dir.get()).absolute()}")
                self.log_message("=" * 50)

                # 显示成功消息
                self.root.after(0, lambda: messagebox.showinfo("成功",
                    f"转换完成!\n\n"
                    f"处理了 {len(images)} 个图像\n"
                    f"清单标签: {self.manifest_label.get()}\n"
                    f"输出位置: {Path(self.output_dir.get()).absolute()}"))

            finally:
                sys.stdout = original_stdout

        except Exception as e:
            error_msg = f"错误: {str(e)}"
            self.log_message(error_msg)
            self.log_message("=" * 50)
            self.root.after(0, lambda: messagebox.showerror("转换错误", f"转换过程中发生错误:\n{str(e)}"))

        finally:
            # 恢复UI状态
            self.root.after(0, self.conversion_finished)

    def conversion_finished(self):
        """转换完成后的清理工作"""
        self.progress.stop()
        self.convert_button.config(state='normal')
        self.update_status("转换完成")


class LogRedirector:
    """将print输出重定向到GUI日志"""
    def __init__(self, log_func):
        self.log_func = log_func

    def write(self, message):
        if message.strip():
            self.log_func(message.strip())

    def flush(self):
        pass


def main():
    root = tk.Tk()
    app = PDF2IIIFGui(root)

    # 设置窗口居中
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()


if __name__ == "__main__":
    main()
