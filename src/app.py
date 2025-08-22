import tkinter as tk

from src.config import AppConfig
from src.logger import LogManager, ConversionLogger
from src.ui.ui_components import UIBuilder
from src.conversion_controller import Converter


class PDF2IIIFApp:
    """PDF转IIIF应用程序类，负责组装各个组件"""
    def __init__(self):
        # 创建主窗口
        self.root = tk.Tk()
        
        # 初始化组件
        self.config = AppConfig()
        self.log_manager = LogManager(self.root)
        self.conversion_logger = ConversionLogger(self.log_manager)
        self.ui_builder = UIBuilder(self.root, self.config, self.log_manager)
        self.converter = Converter(self.config, self.ui_builder, self.conversion_logger)
        
        # 设置UI
        self.ui_builder.setup_main_window()
        
        # 绑定转换按钮事件
        self.ui_builder.on_convert_click = self.converter.start_conversion
        
        # 启动日志队列检查
        self.log_manager.check_queue()

    def run(self):
        """运行应用程序"""
        self.root.mainloop()


def main():
    app = PDF2IIIFApp()
    app.run()


if __name__ == "__main__":
    main()
