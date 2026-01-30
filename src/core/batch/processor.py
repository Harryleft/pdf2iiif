# -*- coding: utf-8 -*-
"""
批处理模块

提供PDF批量转换功能。
"""

import concurrent.futures
import traceback
import os
from pathlib import Path
from typing import Dict, Any, List, Callable, Optional, TYPE_CHECKING
import logging

# 条件导入psutil模块
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# from ..conversion.orchestrator import ConversionOrchestrator  # 依赖 iiif_prezi3

logger = logging.getLogger(__name__)


class BatchProcessor:
    """批处理器

    业务目标: 高效处理大量PDF文件的转换
    设计原则: 支持并发处理和资源监控
    """

    def __init__(self, config: Any):
        """
        初始化批处理器

        Args:
            config: 配置对象
        """
        self.config = config
        self.logger = logging.getLogger(f"{__name__}.BatchProcessor")

    def get_optimal_concurrent_count(self) -> int:
        """
        根据系统资源获取最优并发任务数

        业务目标: 在保证系统稳定性的前提下最大化批处理效率
        策略: 采用保守的并发策略，避免资源耗尽导致转换失败
        """
        try:
            cpu_count = os.cpu_count() or 2

            # 基础计算：保守估计，使用CPU核心数的1.5倍
            base_count = max(1, min(cpu_count * 3 // 2, 8))

            # 如果有psutil，根据内存调整
            if HAS_PSUTIL:
                try:
                    memory_gb = psutil.virtual_memory().total / (1024**3)
                    if memory_gb < 4:
                        base_count = max(1, base_count - 1)
                    elif memory_gb > 16:
                        base_count = min(base_count + 1, 8)
                except Exception:
                    pass

            # 考虑用户配置但不超过安全值
            user_config = self.config.max_concurrent_jobs.get()
            optimal_count = min(user_config, base_count)

            return optimal_count
        except Exception:
            return max(1, min(self.config.max_concurrent_jobs.get(), 4))

    def run_batch(
        self,
        logger_obj: Any,
        is_pdf_processed_cb: Callable[[str], bool],
        convert_single_pdf_cb: Callable[[str, int, int], Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        执行批处理：扫描、过滤、并发转换，返回统计与文件列表

        业务流程:
        1. 资源预检查 - 确保系统有足够资源
        2. 文件扫描 - 发现所有待处理的PDF文件
        3. 智能过滤 - 跳过已处理的文件，支持断点续传
        4. 并发转换 - 使用线程池提高处理效率
        5. 结果统计 - 提供详细的处理报告

        业务价值: 大幅提升大量PDF文件的转换效率，支持断点续传

        Returns:
            批处理结果字典
        """
        # 检查系统资源
        try:
            self._check_system_resources()
            logger_obj.log_message("系统资源检查通过")
        except Exception as e:
            logger_obj.log_message(f"系统资源检查失败: {e}")
            return {
                'pdf_files': [],
                'unprocessed_files': [],
                'skipped_count': 0,
                'successful': 0,
                'failed': 0,
            }

        # 获取所有PDF文件
        folder_path = Path(self.config.batch_folder_path.get())
        pdf_files = list(folder_path.glob("*.pdf"))

        # 过滤已处理的PDF文件
        unprocessed_files = []
        skipped_count = 0
        for pdf_file in pdf_files:
            if is_pdf_processed_cb(pdf_file):
                skipped_count += 1
                logger_obj.log_message(f"跳过已处理文件: {pdf_file.name}")
            else:
                unprocessed_files.append(pdf_file)

        # 获取最优并发数
        optimal_concurrent = self.get_optimal_concurrent_count()

        logger_obj.log_message(f"开始批处理转换，共找到 {len(pdf_files)} 个PDF文件")
        logger_obj.log_message(f"跳过已处理: {skipped_count} 个文件")
        logger_obj.log_message(f"待处理: {len(unprocessed_files)} 个文件")
        logger_obj.log_message(f"用户配置并发数: {self.config.max_concurrent_jobs.get()}")
        logger_obj.log_message(f"实际使用并发数: {optimal_concurrent}")

        successful_conversions = 0
        failed_conversions = 0
        manifest_infos = []

        if not unprocessed_files:
            return {
                'pdf_files': pdf_files,
                'unprocessed_files': unprocessed_files,
                'skipped_count': skipped_count,
                'successful': successful_conversions,
                'failed': failed_conversions,
            }

        # 使用线程池并发处理
        with concurrent.futures.ThreadPoolExecutor(max_workers=optimal_concurrent) as executor:
            future_to_pdf = {
                executor.submit(convert_single_pdf_cb, pdf_file, i + 1, len(unprocessed_files)): pdf_file
                for i, pdf_file in enumerate(unprocessed_files)
            }

            for future in concurrent.futures.as_completed(future_to_pdf, timeout=3600):
                pdf_file = future_to_pdf[future]
                try:
                    result = future.result(timeout=300)
                    if isinstance(result, dict):
                        if result.get('success'):
                            successful_conversions += 1
                            mi = result.get('manifest_info')
                            if mi:
                                manifest_infos.append(mi)
                            logger_obj.log_message(f"✓ {pdf_file.name} 转换成功")
                        else:
                            failed_conversions += 1
                            logger_obj.log_message(f"✗ {pdf_file.name} 转换失败")
                    elif result:
                        successful_conversions += 1
                        logger_obj.log_message(f"✓ {pdf_file.name} 转换成功")
                    else:
                        failed_conversions += 1
                        logger_obj.log_message(f"✗ {pdf_file.name} 转换失败")
                except concurrent.futures.TimeoutError:
                    failed_conversions += 1
                    logger_obj.log_message(f"✗ {pdf_file.name} 转换超时（超过5分钟）")
                except Exception as e:
                    failed_conversions += 1
                    error_detail = f"✗ {pdf_file.name} 转换异常: {str(e)}\n"
                    error_detail += f"错误类型: {type(e).__name__}\n"
                    error_detail += f"堆栈跟踪:\n{traceback.format_exc()}"
                    logger_obj.log_message(error_detail)

        return {
            'pdf_files': pdf_files,
            'unprocessed_files': unprocessed_files,
            'skipped_count': skipped_count,
            'successful': successful_conversions,
            'failed': failed_conversions,
            'manifest_infos': manifest_infos,
        }

    def _check_system_resources(self) -> None:
        """
        检查系统资源是否足够进行批处理

        业务目标: 在批处理开始前预检查资源，避免中途失败
        资源要求: 确保每个转换任务都有足够的内存和磁盘空间

        Raises:
            Exception: 资源不足时抛出
        """
        try:
            if HAS_PSUTIL:
                try:
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage(os.getcwd())

                    if memory.available < 1024 * 1024 * 1024:
                        raise Exception(f"可用内存不足: {memory.available / (1024**3):.1f}GB < 1GB")

                    if disk.free < 10 * 1024 * 1024 * 1024:
                        raise Exception(f"可用磁盘空间不足: {disk.free / (1024**3):.1f}GB < 10GB")
                except Exception as e:
                    raise Exception(f"系统资源检查失败: {e}")
            else:
                # 没有psutil时，只进行基本的磁盘空间检查
                try:
                    import shutil
                    total, used, free = shutil.disk_usage(os.getcwd())
                    if free < 10 * 1024 * 1024 * 1024:
                        raise Exception(f"可用磁盘空间不足: {free / (1024**3):.1f}GB < 10GB")
                except Exception as e:
                    raise Exception(f"磁盘空间检查失败: {e}")

        except Exception as e:
            raise Exception(f"系统资源检查失败: {e}")
