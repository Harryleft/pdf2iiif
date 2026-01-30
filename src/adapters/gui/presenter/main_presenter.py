# -*- coding: utf-8 -*-
"""
主展示器

实现MVP模式中的Presenter，连接视图和业务逻辑。
"""

import threading
import tkinter.messagebox as messagebox
from pathlib import Path
from typing import Dict, Any, List, Optional

from ...core.config import Constants, ConfigValidator
from ...core.conversion.orchestrator import ConversionOrchestrator
from ...core.batch.processor import BatchProcessor
from ...infrastructure.logging import LogManager, ConversionLogger
from ...infrastructure.i18n.pinyin import to_pinyin
from ...interfaces import UIPresenter, UIObserver


class MainPresenter(UIPresenter):
    """主展示器 - MVP模式中的Presenter

    业务目标: 连接视图和业务逻辑，处理用户交互
    设计原则: 保持视图和业务逻辑的解耦
    """

    def __init__(self, root):
        """
        初始化主展示器

        Args:
            root: Tkinter根窗口
        """
        self.root = root
        self.observers: List[UIObserver] = []

        # 导入配置（避免循环导入）
        from src.config import AppConfig
        self.config = AppConfig()

        # 创建业务组件
        self.log_manager = LogManager(self.root)
        self.conversion_logger = ConversionLogger(self.log_manager)
        self.conversion_orchestrator = ConversionOrchestrator(self.config)
        self.batch_processor = BatchProcessor(self.config)

        # 创建视图
        from .views.main_view import MainView
        self.view = MainView(self.root, self.config, self.log_manager)

    def initialize(self) -> None:
        """初始化展示器"""
        self.view.setup_ui()
        self.view.bind_event('convert', self.on_convert_click)
        self.view.bind_event('file_selected', self.on_file_selected)
        self.view.bind_event('folder_selected', self.on_folder_selected)
        self.view.bind_event('settings_change', self.on_settings_change)

    def on_file_selected(self, file_path: str) -> None:
        """
        文件选择时调用

        Args:
            file_path: 选中的文件路径
        """
        try:
            self.config.parse_pdf_path(file_path)
            self._notify_observers('on_file_selected', file_path=file_path)
        except Exception as e:
            self._show_error(f"解析文件路径失败: {e}")

    def on_folder_selected(self, folder_path: str) -> None:
        """
        文件夹选择时调用

        Args:
            folder_path: 选中的文件夹路径
        """
        self.config.batch_folder_path.set(folder_path)
        self._notify_observers('on_folder_selected', folder_path=folder_path)

    def on_convert_click(self) -> None:
        """转换按钮点击时调用"""
        # 验证输入
        if not self._validate_inputs():
            return

        # 验证配置
        config_errors = ConfigValidator.validate_all(self.config)
        if config_errors:
            error_msg = "\n".join(config_errors)
            self._show_error(f"配置验证失败:\n{error_msg}")
            return

        # 禁用UI并启动进度条
        self.view.show_progress(True)
        self._notify_observers('on_conversion_start')

        # 启动转换线程
        if self.config.is_batch_mode.get():
            thread = threading.Thread(target=self._batch_conversion_thread)
        else:
            thread = threading.Thread(target=self._single_conversion_thread)

        thread.daemon = True
        thread.start()

    def on_settings_change(self, key: str, value: Any) -> None:
        """
        设置变更时调用

        Args:
            key: 设置项键名
            value: 新值
        """
        self._notify_observers('on_settings_change', key=key, value=value)

    def attach_observer(self, observer: UIObserver) -> None:
        """
        附加观察者

        Args:
            observer: UI观察者实例
        """
        if observer not in self.observers:
            self.observers.append(observer)

    def detach_observer(self, observer: UIObserver) -> None:
        """
        分离观察者

        Args:
            observer: UI观察者实例
        """
        if observer in self.observers:
            self.observers.remove(observer)

    def start_log_check(self) -> None:
        """启动日志队列检查"""
        self.log_manager.check_queue()

    def _single_conversion_thread(self) -> None:
        """单文件转换线程"""
        try:
            self.conversion_logger.start_logging(self.config)
            original_stdout = self.conversion_logger.redirect_stdout()

            try:
                # 从PDF路径解析元数据
                self.config.parse_pdf_path(self.config.pdf_path.get())

                result = self.conversion_orchestrator.convert_single(
                    pdf_path=self.config.pdf_path.get(),
                    collection_label=self.config.collection_label.get(),
                    issue_number=self.config.issue_number.get(),
                    metadata=self.config.metadata,
                    manifest_label=self.config.manifest_label.get(),
                    manifest_summary=self.config.manifest_summary.get(),
                    observer=self
                )

                self.root.after(0, lambda: self._handle_conversion_result(result))

            finally:
                import sys
                sys.stdout = original_stdout

        except Exception as e:
            self.conversion_logger.log_error(e)
            self.root.after(0, lambda: self._show_error(f"转换过程中发生错误:\n{str(e)}"))

        finally:
            self.root.after(0, self._stop_progress)

    def _batch_conversion_thread(self) -> None:
        """批处理转换线程"""
        try:
            self.conversion_logger.start_logging(self.config)
            original_stdout = self.conversion_logger.redirect_stdout()

            try:
                batch_result = self.batch_processor.run_batch(
                    self.conversion_logger,
                    self.conversion_orchestrator.check_pdf_processed,
                    self._convert_single_pdf
                )

                self.root.after(0, lambda: self._handle_batch_result(batch_result))

            finally:
                import sys
                sys.stdout = original_stdout

        except Exception as e:
            self.conversion_logger.log_error(e)
            self.root.after(0, lambda: self._show_error(f"批处理过程中发生错误:\n{str(e)}"))

        finally:
            self.root.after(0, self._stop_progress)

    def _convert_single_pdf(self, pdf_file, current_index, total_count):
        """转换单个PDF文件（用于批处理）"""
        from ...core.metadata import LabelGenerator

        pdf_path = Path(pdf_file)
        self.conversion_logger.log_message(f"[{current_index}/{total_count}] 开始处理: {pdf_path.name}")

        label_generator = LabelGenerator()
        file_issue_number = pdf_path.stem
        file_collection_label = pdf_path.parent.name

        batch_labels = label_generator.generate_batch_labels(file_collection_label, file_issue_number)
        file_metadata = list(self.config.metadata)
        if not any(item[0] == '来源文件' for item in file_metadata):
            file_metadata.append(('来源文件', file_issue_number))

        result = self.conversion_orchestrator.convert_single(
            pdf_path=str(pdf_file),
            collection_label=file_collection_label,
            issue_number=file_issue_number,
            metadata=file_metadata,
            manifest_label=batch_labels['label'],
            manifest_summary=batch_labels['summary'],
            update_collection=False
        )

        return {"success": bool(result.get("success")), "manifest_info": result.get("manifest_info")}

    def _validate_inputs(self) -> bool:
        """验证输入参数"""
        if self.config.is_batch_mode.get():
            ok, err = self._validate_batch_inputs()
            if not ok:
                self._show_error(err)
                return False
        else:
            ok, err = self._validate_single_input()
            if not ok:
                self._show_error(err)
                return False
        return True

    def _validate_batch_inputs(self):
        """验证批处理输入"""
        folder = self.config.batch_folder_path.get()
        if not folder:
            return False, "请先选择批处理文件夹"
        folder_path = Path(folder)
        if not folder_path.exists():
            return False, "选择的文件夹不存在"
        if not list(folder_path.glob("*.pdf")):
            return False, "所选文件夹中没有找到PDF文件"
        return True, None

    def _validate_single_input(self):
        """验证单文件输入"""
        pdf = self.config.pdf_path.get()
        if not pdf:
            return False, "请先选择PDF文件"
        if not Path(pdf).exists():
            return False, "选择的PDF文件不存在"
        return True, None

    def _handle_conversion_result(self, result: Dict[str, Any]) -> None:
        """处理转换结果"""
        if not result.get("success"):
            self._show_warning("没有从PDF中提取到图像")
            return

        image_count = result.get("image_count", 0)
        self.conversion_logger.log_completion(image_count, self.config.output_dir.get())

        self._show_info(
            f"转换完成!\n\n"
            f"处理了 {image_count} 个图像\n"
            f"清单标签: {self.config.manifest_label.get()}\n"
            f"输出位置: {Path(self.config.output_dir.get()).absolute()}"
        )

        self._notify_observers('on_conversion_complete', result=result)

    def _handle_batch_result(self, batch_result: Dict[str, Any]) -> None:
        """处理批处理结果"""
        pdf_files = batch_result['pdf_files']
        unprocessed_files = batch_result['unprocessed_files']
        skipped_count = batch_result['skipped_count']
        successful_conversions = batch_result['successful']
        failed_conversions = batch_result['failed']

        if not unprocessed_files:
            self.conversion_logger.log_message("所有文件均已处理，批处理完成")
            self._show_info("所有PDF文件均已处理，无需重新转换。")
            return

        self.conversion_logger.log_message(f"批处理转换完成!")
        self.conversion_logger.log_message(f"成功: {successful_conversions} 个文件")
        self.conversion_logger.log_message(f"失败: {failed_conversions} 个文件")
        self.conversion_logger.log_message(f"输出位置: {Path(self.config.output_dir.get()).absolute()}")

        self._show_info(
            f"批处理转换完成!\n\n"
            f"总文件数: {len(pdf_files)}\n"
            f"跳过已处理: {skipped_count} 个\n"
            f"成功转换: {successful_conversions} 个\n"
            f"转换失败: {failed_conversions} 个\n"
            f"输出位置: {Path(self.config.output_dir.get()).absolute()}"
        )

        self._notify_observers('on_conversion_complete', result=batch_result)

    def _stop_progress(self) -> None:
        """停止进度条"""
        self.view.show_progress(False)

    def _show_error(self, message: str) -> None:
        """显示错误消息"""
        self.view.show_error(message)

    def _show_warning(self, message: str) -> None:
        """显示警告消息"""
        messagebox.showwarning("警告", message)

    def _show_info(self, message: str) -> None:
        """显示信息消息"""
        self.view.show_info(message)

    def _notify_observers(self, method: str, **kwargs) -> None:
        """通知所有观察者"""
        for observer in self.observers:
            getattr(observer, method)(**kwargs)

    # UIObserver接口实现
    def on_conversion_start(self) -> None:
        """转换开始时调用"""
        self.conversion_logger.log_message("开始转换...")

    def on_conversion_progress(self, progress: int, message: str) -> None:
        """转换进度更新时调用"""
        self.view.update_progress(progress)
        self.conversion_logger.log_message(message)

    def on_conversion_complete(self, result: Dict[str, Any]) -> None:
        """转换完成时调用"""
        self.conversion_logger.log_message("转换完成!")

    def on_conversion_error(self, error: Exception) -> None:
        """转换出错时调用"""
        self.conversion_logger.log_error(error)

    def on_log_message(self, message: str) -> None:
        """日志消息回调"""
        self.view.log_message(message)
