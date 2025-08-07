import threading
from pathlib import Path
from tkinter import messagebox

# 导入原有的功能函数
from main import extract_images_from_pdf, generate_iiif, ensure_dirs, update_output_paths, update_newspaper_collection, to_pinyin


class Converter:
    """转换器类，负责处理PDF到IIIF的转换逻辑"""
    def __init__(self, config, ui_builder, logger):
        self.config = config
        self.ui_builder = ui_builder
        self.logger = logger

    def validate_inputs(self):
        """验证输入参数"""
        if not self.config.pdf_path.get():
            messagebox.showerror("错误", "请先选择PDF文件")
            return False

        if not Path(self.config.pdf_path.get()).exists():
            messagebox.showerror("错误", "选择的PDF文件不存在")
            return False

        return True

    def start_conversion(self):
        """开始转换过程"""
        print("Converter.start_conversion方法被调用")
        if not self.validate_inputs():
            print("输入验证失败")
            return

        # 从PDF路径解析元数据
        self.config.parse_pdf_path(self.config.pdf_path.get())

        print("输入验证成功，准备开始转换")

        # 禁用转换按钮并启动进度条
        self.ui_builder.start_progress()

        # 在新线程中执行转换
        thread = threading.Thread(target=self.conversion_thread)
        thread.daemon = True
        thread.start()

    def conversion_thread(self):
        """转换线程"""
        try:
            # 开始记录日志
            self.logger.start_logging(self.config)

            # 更新输出路径
            update_output_paths(self.config.output_dir.get())

            # 确保输出目录存在
            self.logger.log_message("创建输出目录...")
            ensure_dirs()

            # 提取图像
            self.logger.log_message("从PDF提取图像...")

            # 重定向标准输出到日志
            original_stdout = self.logger.redirect_stdout()

            try:
                images = extract_images_from_pdf(self.config.pdf_path.get())

                if not images:
                    self.logger.log_message("警告: 没有从PDF中提取到图像")
                    self.ui_builder.root.after(0, lambda: messagebox.showwarning("警告", "没有从PDF中提取到图像"))
                    return

                self.logger.log_message(f"成功提取 {len(images)} 个图像")
                
                # 记录临时目录路径用于后续清理
                temp_dir = images[0].parent if images else None

                # 生成IIIF，使用用户配置的参数
                self.logger.log_message("生成IIIF清单和瓦片...")
                manifest_info = generate_iiif(
                    images=images,
                    pdf=self.config.pdf_path.get(),
                    collection_label=self.config.collection_label.get(),
                    issue_number=self.config.issue_number.get(),
                    metadata=self.config.metadata,
                    manifest_label=self.config.manifest_label.get(),
                    manifest_summary=self.config.manifest_summary.get(),
                    base_uri=self.config.base_uri.get(),
                    base_image_uri=self.config.base_image_uri.get(),
                    output_path=self.config.output_dir.get(),
                    tile_size=self.config.tile_size.get()
                )

                # --- 更新报纸集合 ---
                self.logger.log_message("更新报刊Collection...")
                collection_slug = to_pinyin(self.config.collection_label.get())
                collection_path = Path(self.config.output_dir.get()) / 'iiif' / collection_slug / 'collection.json'
                update_newspaper_collection(
                    collection_path=collection_path,
                    collection_label=self.config.collection_label.get(),
                    manifest_info=manifest_info,
                    base_uri=self.config.base_uri.get()
                )

                # 记录完成信息
                self.logger.log_completion(len(images), self.config.output_dir.get())

                # 显示成功消息
                self.ui_builder.root.after(0, lambda: messagebox.showinfo("成功",
                    f"转换完成!\n\n"
                    f"处理了 {len(images)} 个图像\n"
                    f"清单标签: {self.config.manifest_label.get()}\n"
                    f"输出位置: {Path(self.config.output_dir.get()).absolute()}"))

            finally:
                # 恢复标准输出
                import sys
                sys.stdout = original_stdout
                
                # 清理临时目录
                if 'temp_dir' in locals() and temp_dir and temp_dir.exists():
                    try:
                        import shutil
                        shutil.rmtree(temp_dir)
                        self.logger.log_message(f"已清理临时目录: {temp_dir}")
                    except Exception as cleanup_error:
                        self.logger.log_message(f"清理临时目录失败: {cleanup_error}")

        except Exception as e:
            # 记录错误信息
            self.logger.log_error(e)
            # 使用默认参数捕获e的当前值，避免闭包问题
            self.ui_builder.root.after(0, lambda e=e: messagebox.showerror("转换错误", f"转换过程中发生错误:\n{str(e)}"))

        finally:
            # 恢复UI状态
            self.ui_builder.root.after(0, self.ui_builder.stop_progress)