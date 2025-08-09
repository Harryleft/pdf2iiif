import threading
import concurrent.futures
from pathlib import Path
import time
import tkinter.messagebox as messagebox
import re

# 导入原有的功能函数（统一绝对导入）
from src.utils import extract_images_from_pdf, update_newspaper_collection
from src.iiif_generator import generate_iiif
from src.utils import to_pinyin, ensure_dirs
from src.config import PathConfig


class Converter:
    """转换器类，负责处理PDF到IIIF的转换逻辑"""
    def __init__(self, config, ui_builder, logger):
        self.config = config
        self.ui_builder = ui_builder
        self.logger = logger

    def validate_inputs(self):
        """验证输入参数"""
        if self.config.is_batch_mode.get():
            ok, err = self._validate_batch_inputs()
            if not ok:
                messagebox.showerror("错误", err)
                return False
        else:
            ok, err = self._validate_single_input()
            if not ok:
                messagebox.showerror("错误", err)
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
        """单文件转换线程（UI包装），复用内部处理函数"""
        try:
            # 开始记录日志
            self.logger.start_logging(self.config)
            # 重定向标准输出到日志
            original_stdout = self.logger.redirect_stdout()
            try:
                result = self._process_pdf(
                    pdf_path=self.config.pdf_path.get(),
                    collection_label=self.config.collection_label.get(),
                    issue_number=self.config.issue_number.get(),
                    metadata=self.config.metadata,
                    manifest_label=self.config.manifest_label.get(),
                    manifest_summary=self.config.manifest_summary.get(),
                )

                # 根据结果反馈UI
                import tkinter.messagebox as messagebox
                if not result.get("success"):
                    self.ui_builder.root.after(0, lambda: messagebox.showwarning("警告", "没有从PDF中提取到图像"))
                    return

                image_count = result.get("image_count", 0)
                self.logger.log_completion(image_count, self.config.output_dir.get())

                self.ui_builder.root.after(
                    0,
                    lambda: messagebox.showinfo(
                        "成功",
                        f"转换完成!\n\n"
                        f"处理了 {image_count} 个图像\n"
                        f"清单标签: {self.config.manifest_label.get()}\n"
                        f"输出位置: {Path(self.config.output_dir.get()).absolute()}",
                    ),
                )
            finally:
                # 恢复标准输出
                import sys
                sys.stdout = original_stdout

        except Exception as e:
            # 记录错误信息
            self.logger.log_error(e)
            # 使用默认参数捕获e的当前值，避免闭包问题
            import tkinter.messagebox as messagebox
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
                import tkinter.messagebox as messagebox
                self.ui_builder.root.after(0, lambda: messagebox.showinfo("批处理完成", "所有PDF文件均已处理，无需重新转换。"))
                return
            

            
            # 确保输出目录存在
            self.logger.log_message("创建输出目录...")
            # ensure_dirs()
            
            # 重定向标准输出到日志
            original_stdout = self.logger.redirect_stdout()
            
            try:
                # 使用线程池进行并行处理
                successful_conversions = 0
                failed_conversions = 0
                
                # 每次批处理前清空收集容器
                self._batch_manifest_infos = []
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

                # 在主线程一次性更新报刊 Collection，避免并发覆盖
                try:
                    if self._batch_manifest_infos:
                        self.logger.log_message("批量更新报刊Collection...")
                        # collection_label 一致性：批处理文件夹下同一报刊
                        sample_pdf = unprocessed_files[0]
                        collection_label = Path(sample_pdf).parent.name
                        collection_slug = to_pinyin(collection_label)
                        collection_path = Path(self.config.output_dir.get()) / 'iiif' / collection_slug / 'collection.json'

                        for manifest_info in self._batch_manifest_infos:
                            update_newspaper_collection(
                                collection_path=collection_path,
                                collection_label=collection_label,
                                manifest_info=manifest_info,
                                base_uri=self.config.base_uri.get(),
                            )
                except Exception as batch_update_error:
                    self.logger.log_message(f"批量更新报刊Collection失败: {batch_update_error}")
                
                # 显示完成消息
                import tkinter.messagebox as messagebox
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
            import tkinter.messagebox as messagebox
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
            
            # 计算文件特定参数并复用内部处理函数
            pdf_path = Path(pdf_file)
            file_issue_number = pdf_path.stem
            file_collection_label = pdf_path.parent.name
            file_manifest_label = f"{file_collection_label} - {file_issue_number}"
            file_manifest_summary = f"{file_collection_label} - {file_issue_number}"

            file_metadata = list(self.config.metadata)
            if not any(item[0] == '来源文件' for item in file_metadata):
                # 使用不带扩展名的文件名
                file_metadata.append(('来源文件', file_issue_number))

            result = self._process_pdf(
                pdf_path=str(pdf_file),
                collection_label=file_collection_label,
                issue_number=file_issue_number,
                metadata=file_metadata,
                manifest_label=file_manifest_label,
                manifest_summary=file_manifest_summary,
                update_collection=False,
            )

            # 成功则收集 manifest_info，供批量一次性写入集合
            if result.get("success") and result.get("manifest_info"):
                try:
                    if not hasattr(self, "_batch_manifest_infos"):
                        self._batch_manifest_infos = []
                    if not hasattr(self, "_batch_collect_lock"):
                        import threading as _threading
                        self._batch_collect_lock = _threading.Lock()
                    with self._batch_collect_lock:
                        self._batch_manifest_infos.append(result["manifest_info"])
                except Exception as collect_error:
                    self.logger.log_message(f"收集 manifest 信息失败: {collect_error}")

            return bool(result.get("success"))
                
        except Exception as e:
            self.logger.log_message(f"转换 {pdf_file.name} 时发生错误: {str(e)}")
            return False

    def _process_pdf(self, pdf_path, collection_label, issue_number, metadata, manifest_label, manifest_summary, update_collection=True):
        """
        纯业务处理：提取图像、生成IIIF、更新集合、清理临时目录。
        返回结构: {"success": bool, "image_count": int, "manifest_info": dict|None}
        """
        # 1) 提取图像
        images, temp_dir = self._extract_images(pdf_path)
        if not images:
            return {"success": False, "image_count": 0, "manifest_info": None}

        # 2) 外部模式下持久化
        use_external = bool(getattr(self.config, 'use_external_image_server').get())
        if use_external:
            ok, images = self._persist_if_external(images, collection_label, issue_number)
            if not ok:
                return {"success": False, "image_count": 0, "manifest_info": None}

        # 3) 计算 base_image_uri
        base_image_uri = self._compute_base_image_uri(use_external)

        # 4) 生成 Manifest
        manifest_info = self._generate_manifest(
            images=images,
            pdf=pdf_path,
            collection_label=collection_label,
            issue_number=issue_number,
            metadata=metadata,
            manifest_label=manifest_label,
            manifest_summary=manifest_summary,
            base_image_uri=base_image_uri,
            use_external=use_external,
        )

        # 5) 更新集合（单文件或非批处理时）
        if update_collection and manifest_info:
            self._update_collection_single(collection_label, manifest_info)

        # 6) 清理临时目录
        self._cleanup_temp(temp_dir)

        return {"success": True, "image_count": len(images), "manifest_info": manifest_info}

    # ----------------- 私有辅助方法（仅在本文件内使用） -----------------
    def _validate_batch_inputs(self):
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
        pdf = self.config.pdf_path.get()
        if not pdf:
            return False, "请先选择PDF文件"
        if not Path(pdf).exists():
            return False, "选择的PDF文件不存在"
        return True, None

    def _extract_images(self, pdf_path):
        self.logger.log_message("从PDF提取图像...")
        images = extract_images_from_pdf(pdf_path)
        if not images:
            self.logger.log_message("警告: 没有从PDF中提取到图像")
            return [], None
        self.logger.log_message(f"成功提取 {len(images)} 个图像")
        temp_dir = images[0].parent if images else None
        return images, temp_dir

    def _persist_if_external(self, images, collection_label, issue_number):
        try:
            collection_slug = to_pinyin(collection_label)
            issue_slug = to_pinyin(issue_number)
            raw_root = Path(self.config.output_dir.get()) / PathConfig.RAW_IMAGES_DIR_NAME / collection_slug / issue_slug
            raw_root.mkdir(parents=True, exist_ok=True)
            self.logger.log_message(f"外部图像服务器模式：持久化拆分图像到 {raw_root}")
            import shutil
            persisted_images = []
            for img in images:
                target = raw_root / img.name
                shutil.copy2(img, target)
                persisted_images.append(target)
            return True, persisted_images
        except Exception as persist_error:
            self.logger.log_message(f"持久化拆分图像失败: {persist_error}")
            return False, []

    def _compute_base_image_uri(self, use_external):
        if not use_external:
            return self.config.base_image_uri.get()
        cantaloupe_base = getattr(self.config, 'cantaloupe_base_url').get()
        ver_major = str(self.config.api_version.get()).split('.')[0]
        if not ver_major:
            ver_major = '3'
        return f"{cantaloupe_base}/iiif/{ver_major}"

    def _generate_manifest(self, images, pdf, collection_label, issue_number, metadata, manifest_label, manifest_summary, base_image_uri, use_external):
        self.logger.log_message("生成IIIF清单和瓦片/服务...")
        return generate_iiif(
            images=images,
            pdf=pdf,
            collection_label=collection_label,
            issue_number=issue_number,
            metadata=metadata,
            manifest_label=manifest_label,
            manifest_summary=manifest_summary,
            base_uri=self.config.base_uri.get(),
            base_image_uri=base_image_uri,
            output_path=self.config.output_dir.get(),
            tile_size=self.config.tile_size.get(),
            use_external_image_server=use_external,
        )

    def _update_collection_single(self, collection_label, manifest_info):
        self.logger.log_message("更新报刊Collection...")
        collection_slug = to_pinyin(collection_label)
        collection_path = Path(self.config.output_dir.get()) / 'iiif' / collection_slug / 'collection.json'
        update_newspaper_collection(
            collection_path=collection_path,
            collection_label=collection_label,
            manifest_info=manifest_info,
            base_uri=self.config.base_uri.get(),
        )

    def _batch_update_collections(self, collection_label, manifest_infos):
        if not manifest_infos:
            return
        self.logger.log_message("批量更新报刊Collection...")
        # 先按(卷,期)从小到大排序，无法解析的放在末尾，最后按 id 保证稳定性
        try:
            manifest_infos = sorted(manifest_infos, key=self._sort_key_for_manifest_info)
        except Exception as sort_error:
            self.logger.log_message(f"排序清单条目失败，按原顺序写入: {sort_error}")
        collection_slug = to_pinyin(collection_label)
        collection_path = Path(self.config.output_dir.get()) / 'iiif' / collection_slug / 'collection.json'
        for manifest_info in manifest_infos:
            update_newspaper_collection(
                collection_path=collection_path,
                collection_label=collection_label,
                manifest_info=manifest_info,
                base_uri=self.config.base_uri.get(),
            )

    def _cleanup_temp(self, temp_dir):
        if temp_dir and temp_dir.exists():
            try:
                import shutil
                shutil.rmtree(temp_dir)
                self.logger.log_message(f"已清理临时目录: {temp_dir}")
            except Exception as cleanup_error:
                self.logger.log_message(f"清理临时目录失败: {cleanup_error}")
