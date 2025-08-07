import tkinter as tk
from tkinter import scrolledtext, ttk
import queue
import sys
from pathlib import Path
from config import Constants


class LogManager:
    """日志管理类，负责处理日志记录和显示"""
    def __init__(self, root):
        self.root = root
        self.log_queue = queue.Queue()
        self.log_text = None
        self.status_label = None

    def setup_log_area(self, parent):
        """设置日志显示区域"""
        log_frame = tk.LabelFrame(parent, text="处理日志")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # 添加内部padding
        inner_frame = ttk.Frame(log_frame, padding="5")
        inner_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        inner_frame.columnconfigure(0, weight=1)
        inner_frame.rowconfigure(0, weight=1)

        self.log_text = scrolledtext.ScrolledText(inner_frame, height=12, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        return log_frame

    def set_status_label(self, label):
        """设置状态标签"""
        self.status_label = label

    def update_status(self, message):
        """更新状态标签"""
        if self.status_label:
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
            self.root.after(Constants.LOG_CHECK_INTERVAL, self.check_queue)

    def clear_log(self):
        """清除日志"""
        if self.log_text:
            self.log_text.delete(1.0, tk.END)
            self.update_status("日志已清除")


class LogRedirector:
    """将print输出重定向到GUI日志"""
    def __init__(self, log_func):
        self.log_func = log_func

    def write(self, message):
        if message.strip():
            self.log_func(message.strip())

    def flush(self):
        pass


class ConversionLogger:
    """转换过程日志记录器"""
    def __init__(self, log_manager):
        self.log_manager = log_manager

    def start_logging(self, config):
        """开始记录转换过程日志"""
        self.log_manager.log_message(Constants.LOG_SEPARATOR)
        self.log_manager.log_message("开始PDF转IIIF转换...")
        self.log_manager.log_message(f"PDF文件: {config.pdf_path.get()}")
        self.log_manager.log_message(f"输出目录: {config.output_dir.get()}")
        self.log_manager.log_message(f"基础URI: {config.base_uri.get()}")
        self.log_manager.log_message(f"图像URI: {config.base_image_uri.get()}")
        self.log_manager.log_message(f"瓦片大小: {config.tile_size.get()}px")
        self.log_manager.log_message(f"API版本: {config.api_version.get()}")

    def log_message(self, message):
        """记录日志消息，转发到LogManager"""
        self.log_manager.log_message(message)

    def redirect_stdout(self):
        """重定向标准输出到日志"""
        original_stdout = sys.stdout
        sys.stdout = LogRedirector(self.log_manager.log_message)
        return original_stdout

    def log_completion(self, images_count, output_dir):
        """记录完成信息"""
        self.log_manager.log_message("转换完成!")
        self.log_manager.log_message(f"输出文件位于: {Path(output_dir).absolute()}")
        self.log_manager.log_message(Constants.LOG_SEPARATOR)

    def log_error(self, error):
        """记录错误信息"""
        error_msg = f"错误: {str(error)}"
        self.log_manager.log_message(error_msg)
        self.log_manager.log_message(Constants.LOG_SEPARATOR)