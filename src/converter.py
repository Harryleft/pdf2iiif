import threading
import concurrent.futures
from pathlib import Path
from tkinter import messagebox
import time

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
        if self.config.is_batch_mode.get():
            # 批处理模式验证
            if not self.config.batch_folder_path.get():
                messagebox.showerror("错误", "请先选择批处理文件夹")
                return False
            
            folder_path = Path(self.config.batch_folder_path.get())
            if not folder_path.exists():
                messagebox.showerror("错误", "选择的文件夹不存在")
                return False
            
            # 检查文件夹中是否有PDF文件
            pdf_files = list(folder_path.glob("*.pdf"))
            if not pdf_files:
                messagebox.showerror("错误", "所选文件夹中没有找到PDF文件")
                return False
        else:
            # 单文件模式验证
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

        print("输入验证成功，准备开始转换")

        # 禁用转换按钮并启动进度条
        self.ui_builder.start_progress()

        # 根据模式选择转换方法
        if self.config.is_batch_mode.get():
            # 批处理模式
            thread = threading.Thread(target=self.batch_conversion_thread)
        else:
            # 单文件模式
            # 从PDF路径解析元数据
            self.config.parse_pdf_path(self.config.pdf_path.get())
            thread = threading.Thread(target=self.single_conversion_thread)
        
        thread.daemon = True
        thread.start()

    def single_conversion_thread(self):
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
    
    def batch_conversion_thread(self):
        """批处理转换线程"""
        try:
            # 开始记录日志
            self.logger.start_logging(self.config)
            
            # 获取所有PDF文件
            folder_path = Path(self.config.batch_folder_path.get())
            pdf_files = list(folder_path.glob("*.pdf"))
            
            # 过滤已处理的PDF文件
            unprocessed_files = []
            skipped_count = 0
            
            for pdf_file in pdf_files:
                if self.is_pdf_processed(pdf_file):
                    skipped_count += 1
                    self.logger.log_message(f"跳过已处理文件: {pdf_file.name}")
                else:
                    unprocessed_files.append(pdf_file)
            
            self.logger.log_message(f"开始批处理转换，共找到 {len(pdf_files)} 个PDF文件")
            self.logger.log_message(f"跳过已处理: {skipped_count} 个文件")
            self.logger.log_message(f"待处理: {len(unprocessed_files)} 个文件")
            self.logger.log_message(f"最大并发数: {self.config.max_concurrent_jobs.get()}")
            
            # 如果没有需要处理的文件，直接返回
            if not unprocessed_files:
                self.logger.log_message("所有文件均已处理，批处理完成")
                self.ui_builder.root.after(0, lambda: messagebox.showinfo("批处理完成", "所有PDF文件均已处理，无需重新转换。"))
                return
            
            # 更新输出路径
            update_output_paths(self.config.output_dir.get())
            
            # 确保输出目录存在
            self.logger.log_message("创建输出目录...")
            ensure_dirs()
            
            # 重定向标准输出到日志
            original_stdout = self.logger.redirect_stdout()
            
            try:
                # 使用线程池进行并行处理
                successful_conversions = 0
                failed_conversions = 0
                
                with concurrent.futures.ThreadPoolExecutor(max_workers=self.config.max_concurrent_jobs.get()) as executor:
                    # 提交所有任务（仅处理未处理的文件）
                    future_to_pdf = {executor.submit(self.convert_single_pdf, pdf_file, i+1, len(unprocessed_files)): pdf_file 
                                   for i, pdf_file in enumerate(unprocessed_files)}
                    
                    # 处理完成的任务
                    for future in concurrent.futures.as_completed(future_to_pdf):
                        pdf_file = future_to_pdf[future]
                        try:
                            result = future.result()
                            if result:
                                successful_conversions += 1
                                self.logger.log_message(f"✓ {pdf_file.name} 转换成功")
                            else:
                                failed_conversions += 1
                                self.logger.log_message(f"✗ {pdf_file.name} 转换失败")
                        except Exception as e:
                            failed_conversions += 1
                            self.logger.log_message(f"✗ {pdf_file.name} 转换异常: {str(e)}")
                
                # 记录批处理完成信息
                self.logger.log_message(f"批处理转换完成!")
                self.logger.log_message(f"成功: {successful_conversions} 个文件")
                self.logger.log_message(f"失败: {failed_conversions} 个文件")
                self.logger.log_message(f"输出位置: {Path(self.config.output_dir.get()).absolute()}")
                
                # 显示完成消息
                self.ui_builder.root.after(0, lambda: messagebox.showinfo("批处理完成",
                    f"批处理转换完成!\n\n"
                    f"总文件数: {len(pdf_files)}\n"
                    f"跳过已处理: {skipped_count} 个\n"
                    f"成功转换: {successful_conversions} 个\n"
                    f"转换失败: {failed_conversions} 个\n"
                    f"输出位置: {Path(self.config.output_dir.get()).absolute()}"))
                    
            finally:
                # 恢复标准输出
                import sys
                sys.stdout = original_stdout
                
        except Exception as e:
            # 记录错误信息
            self.logger.log_error(e)
            # 使用默认参数捕获e的当前值，避免闭包问题
            self.ui_builder.root.after(0, lambda e=e: messagebox.showerror("批处理错误", f"批处理过程中发生错误:\n{str(e)}"))
        
        finally:
            # 恢复UI状态
            self.ui_builder.root.after(0, self.ui_builder.stop_progress)
    
    def is_pdf_processed(self, pdf_file):
        """检查PDF文件是否已处理（通过检查manifest.json是否存在）"""
        try:
            # 解析PDF文件路径信息
            pdf_path = Path(pdf_file)
            file_issue_number = pdf_path.stem  # 文件名作为期次号
            file_collection_label = pdf_path.parent.name  # 父目录作为报刊名称
            
            # 生成预期的manifest.json路径
            collection_slug = to_pinyin(file_collection_label)
            issue_slug = to_pinyin(file_issue_number)  # 将期号也转换为拼音
            output_dir = Path(self.config.output_dir.get())
            manifest_path = output_dir / "iiif" / collection_slug / issue_slug / "manifest.json"
            
            # 检查manifest.json文件是否存在
            return manifest_path.exists()
            
        except Exception as e:
            # 如果检查过程中出现任何错误，认为文件未处理
            self.logger.log_message(f"检查文件 {pdf_file.name} 处理状态时出错: {str(e)}")
            return False
    
    def convert_single_pdf(self, pdf_file, current_index, total_count):
        """转换单个PDF文件（用于批处理）"""
        try:
            self.logger.log_message(f"[{current_index}/{total_count}] 开始处理: {pdf_file.name}")
            
            # 为当前PDF文件创建独立的配置参数
            pdf_path = Path(pdf_file)
            
            # 从PDF文件名和路径解析独立的元数据
            file_issue_number = pdf_path.stem  # 文件名作为期次号
            file_collection_label = pdf_path.parent.name  # 父目录作为报刊名称
            file_manifest_label = f"{file_collection_label} - {file_issue_number}"  # 动态生成标签
            file_manifest_summary = f"{file_collection_label} - {file_issue_number}"  # 动态生成摘要
            
            # 创建当前文件的独立元数据（基于用户配置但添加文件特定信息）
            file_metadata = list(self.config.metadata)  # 复制用户设置的元数据
            # 添加文件特定的元数据
            if not any(item[0] == '来源文件' for item in file_metadata):
                file_metadata.append(('来源文件', pdf_file.name))
            
            # 提取图像
            images = extract_images_from_pdf(str(pdf_file))
            
            if not images:
                self.logger.log_message(f"警告: 没有从 {pdf_file.name} 中提取到图像")
                return False
            
            # 记录临时目录路径用于后续清理
            temp_dir = images[0].parent if images else None
            
            # 生成IIIF，使用文件特定的参数
            manifest_info = generate_iiif(
                images=images,
                pdf=str(pdf_file),
                collection_label=file_collection_label,  # 使用文件特定的报刊名称
                issue_number=file_issue_number,  # 使用文件特定的期次号
                metadata=file_metadata,  # 使用文件特定的元数据
                manifest_label=file_manifest_label,  # 使用文件特定的标签
                manifest_summary=file_manifest_summary,  # 使用文件特定的摘要
                base_uri=self.config.base_uri.get(),
                base_image_uri=self.config.base_image_uri.get(),
                output_path=self.config.output_dir.get(),
                tile_size=self.config.tile_size.get()
            )
            
            # 更新报纸集合
            collection_slug = to_pinyin(file_collection_label)
            collection_path = Path(self.config.output_dir.get()) / 'iiif' / collection_slug / 'collection.json'
            update_newspaper_collection(
                collection_path=collection_path,
                collection_label=file_collection_label,
                manifest_info=manifest_info,
                base_uri=self.config.base_uri.get()
            )
            
            # 清理临时目录
            if temp_dir and temp_dir.exists():
                try:
                    import shutil
                    shutil.rmtree(temp_dir)
                except Exception as cleanup_error:
                    self.logger.log_message(f"清理临时目录失败: {cleanup_error}")
            
            return True
                
        except Exception as e:
            self.logger.log_message(f"转换 {pdf_file.name} 时发生错误: {str(e)}")
            return False