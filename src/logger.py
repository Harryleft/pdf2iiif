import tkinter as tk
from tkinter import scrolledtext, ttk
import queue
import sys
import threading
from pathlib import Path
from src.config import Constants


class LogManager:
    """日志管理类，负责处理日志记录和显示"""
    def __init__(self, root):
        self.root = root
        self.log_queue = queue.Queue(maxsize=10000)  # 限制队列大小防止内存泄漏
        self.log_text = None
        self.status_label = None
        self._log_lock = threading.Lock()  # 添加锁保护
        self.max_log_lines = 1000  # 最大日志行数
        self.log_lines_count = 0
        self._stop_event = threading.Event()
        self._main_thread_id = threading.get_ident()  # 记录主线程ID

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
        """线程安全的状态更新"""
        if self.status_label:
            if threading.get_ident() == self._main_thread_id:
                # 主线程中直接更新
                self.status_label.config(text=message)
            else:
                # 非主线程中使用after方法
                self.root.after(0, lambda: self.status_label.config(text=message))

    def log_message(self, message):
        """线程安全的日志记录"""
        with self._log_lock:
            try:
                # 非阻塞方式添加消息，队列满时丢弃旧消息
                if self.log_queue.full():
                    try:
                        self.log_queue.get_nowait()  # 丢弃最旧的消息
                    except queue.Empty:
                        pass
                self.log_queue.put(message)
            except Exception:
                pass  # 静默处理队列错误

    def check_queue(self):
        """线程安全的队列检查和显示"""
        if self._stop_event.is_set():
            return
            
        try:
            messages = []
            processed_count = 0
            
            # 批量处理消息，避免阻塞GUI
            while processed_count < 100:  # 每次最多处理100条
                try:
                    message = self.log_queue.get_nowait()
                    messages.append(message)
                    processed_count += 1
                except queue.Empty:
                    break
            
            if messages:
                # 在主线程中更新GUI
                self.root.after(0, lambda: self._update_log_display(messages))
                
        except Exception as e:
            # 静默处理错误，避免影响主程序
            pass
        finally:
            if not self._stop_event.is_set():
                self.root.after(Constants.LOG_CHECK_INTERVAL, self.check_queue)
    
    def _update_log_display(self, messages):
        """在主线程中更新日志显示"""
        if not self.log_text:
            return
            
        for message in messages:
            self.log_text.insert(tk.END, message + "\n")
            self.log_lines_count += 1
            
            # 清理旧日志，防止内存泄漏
            if self.log_lines_count > self.max_log_lines:
                self.log_text.delete(1.0, f"{self.log_lines_count - self.max_log_lines}.0")
                self.log_lines_count = self.max_log_lines
        
        self.log_text.see(tk.END)

    def clear_log(self):
        """清除日志"""
        if self.log_text:
            self.log_text.delete(1.0, tk.END)
            self.log_lines_count = 0
            self.update_status("日志已清除")
    
    def stop(self):
        """停止日志管理器"""
        self._stop_event.set()
    
    def restart(self):
        """重启日志管理器"""
        self._stop_event.clear()
        self.check_queue()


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