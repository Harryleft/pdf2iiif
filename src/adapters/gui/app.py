# -*- coding: utf-8 -*-
"""
GUI应用入口

提供GUI应用程序的入口点。
"""

import tkinter as tk
from typing import Optional


class PDF2IIIFApp:
    """PDF转IIIF应用程序类

    业务目标: 组装各个组件，启动GUI应用
    设计原则: 简洁的应用入口，依赖注入便于测试
    """

    def __init__(self, presenter: 'MainPresenter'):
        """
        初始化应用程序

        Args:
            presenter: 主展示器
        """
        self.presenter = presenter

    def run(self) -> None:
        """运行应用程序"""
        # 设置UI
        self.presenter.initialize()

        # 启动日志队列检查
        if hasattr(self.presenter, 'start_log_check'):
            self.presenter.start_log_check()

        # 运行主循环
        if hasattr(self.presenter, 'root'):
            self.presenter.root.mainloop()


def create_app() -> PDF2IIIFApp:
    """
    创建应用程序实例

    Returns:
        PDF2IIIFApp实例
    """
    # 创建主窗口
    root = tk.Tk()

    # 创建展示器
    from .presenter.main_presenter import MainPresenter
    presenter = MainPresenter(root)

    # 创建应用
    return PDF2IIIFApp(presenter)


def main():
    """主函数"""
    app = create_app()
    app.run()


if __name__ == "__main__":
    main()
