import concurrent.futures
import traceback
import os
from pathlib import Path

# 条件导入psutil模块
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


def get_optimal_concurrent_count(config):
    """根据系统资源获取最优并发任务数"""
    try:
        # 获取系统资源信息
        cpu_count = os.cpu_count() or 2
        
        # 基础计算：保守估计，使用CPU核心数的1.5倍
        base_count = max(1, min(cpu_count * 3 // 2, 8))
        
        # 如果有psutil，根据内存调整
        if HAS_PSUTIL:
            try:
                memory_gb = psutil.virtual_memory().total / (1024**3)
                if memory_gb < 4:
                    base_count = max(1, base_count - 1)  # 低内存时减少并发数
                elif memory_gb > 16:
                    base_count = min(base_count + 1, 8)  # 高内存时适当增加
            except Exception:
                pass  # psutil调用失败时忽略
        
        # 考虑用户配置但不超过安全值
        user_config = config.max_concurrent_jobs.get()
        optimal_count = min(user_config, base_count)
        
        return optimal_count
    except Exception:
        # 出错时返回保守值
        return max(1, min(config.max_concurrent_jobs.get(), 4))


def check_system_resources():
    """检查系统资源是否足够进行批处理"""
    try:
        # 如果有psutil，进行详细的资源检查
        if HAS_PSUTIL:
            try:
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage(os.getcwd())
                
                # 内存检查：至少需要1GB可用内存
                if memory.available < 1024 * 1024 * 1024:
                    raise Exception(f"可用内存不足: {memory.available / (1024**3):.1f}GB < 1GB")
                
                # 磁盘空间检查：至少需要10GB可用空间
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
        
        return True
    except Exception as e:
        raise Exception(f"系统资源检查失败: {e}")


def run_batch(config, logger, is_pdf_processed_cb, convert_single_pdf_cb):
    """执行批处理：扫描、过滤、并发转换，返回统计与文件列表。

    返回 dict:
      {
        'pdf_files': List[Path],
        'unprocessed_files': List[Path],
        'skipped_count': int,
        'successful': int,
        'failed': int,
      }
    """
    # 检查系统资源
    try:
        check_system_resources()
        logger.log_message("系统资源检查通过")
    except Exception as e:
        logger.log_message(f"系统资源检查失败: {e}")
        return {
            'pdf_files': [],
            'unprocessed_files': [],
            'skipped_count': 0,
            'successful': 0,
            'failed': 0,
        }
    
    # 获取所有PDF文件
    folder_path = Path(config.batch_folder_path.get())
    pdf_files = list(folder_path.glob("*.pdf"))

    # 过滤已处理的PDF文件
    unprocessed_files = []
    skipped_count = 0
    for pdf_file in pdf_files:
        if is_pdf_processed_cb(pdf_file):
            skipped_count += 1
            logger.log_message(f"跳过已处理文件: {pdf_file.name}")
        else:
            unprocessed_files.append(pdf_file)

    # 获取最优并发数
    optimal_concurrent = get_optimal_concurrent_count(config)
    
    logger.log_message(f"开始批处理转换，共找到 {len(pdf_files)} 个PDF文件")
    logger.log_message(f"跳过已处理: {skipped_count} 个文件")
    logger.log_message(f"待处理: {len(unprocessed_files)} 个文件")
    logger.log_message(f"用户配置并发数: {config.max_concurrent_jobs.get()}")
    logger.log_message(f"实际使用并发数: {optimal_concurrent}")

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

    with concurrent.futures.ThreadPoolExecutor(max_workers=optimal_concurrent) as executor:
        future_to_pdf = {
            executor.submit(convert_single_pdf_cb, pdf_file, i + 1, len(unprocessed_files)): pdf_file
            for i, pdf_file in enumerate(unprocessed_files)
        }

        for future in concurrent.futures.as_completed(future_to_pdf, timeout=3600):  # 1小时超时
            pdf_file = future_to_pdf[future]
            try:
                result = future.result(timeout=300)  # 5分钟单个任务超时
                # 期望 convert_single_pdf_cb 返回结构: {success: bool, manifest_info: dict|None}
                if isinstance(result, dict):
                    if result.get('success'):
                        successful_conversions += 1
                        mi = result.get('manifest_info')
                        if mi:
                            manifest_infos.append(mi)
                        logger.log_message(f"✓ {pdf_file.name} 转换成功")
                    else:
                        failed_conversions += 1
                        logger.log_message(f"✗ {pdf_file.name} 转换失败")
                elif result:
                    successful_conversions += 1
                    logger.log_message(f"✓ {pdf_file.name} 转换成功")
                else:
                    failed_conversions += 1
                    logger.log_message(f"✗ {pdf_file.name} 转换失败")
            except concurrent.futures.TimeoutError:
                failed_conversions += 1
                logger.log_message(f"✗ {pdf_file.name} 转换超时（超过5分钟）")
                logger.log_message("建议: 尝试减少并发任务数或检查PDF文件大小")
            except Exception as e:
                failed_conversions += 1
                # 记录详细的错误信息和堆栈跟踪
                error_detail = f"✗ {pdf_file.name} 转换异常: {str(e)}\n"
                error_detail += f"错误类型: {type(e).__name__}\n"
                error_detail += f"堆栈跟踪:\n{traceback.format_exc()}"
                logger.log_message(error_detail)
                
                # 根据错误类型提供恢复建议
                if "MemoryError" in str(type(e)):
                    logger.log_message("建议: 尝试减少并发任务数或增加系统内存")
                elif "PermissionError" in str(type(e)):
                    logger.log_message("建议: 检查文件权限或以管理员身份运行")
                elif "FileNotFoundError" in str(type(e)):
                    logger.log_message("建议: 检查文件路径是否正确")
                elif "UnicodeDecodeError" in str(type(e)):
                    logger.log_message("建议: PDF文件可能损坏，尝试重新下载或转换")

    return {
        'pdf_files': pdf_files,
        'unprocessed_files': unprocessed_files,
        'skipped_count': skipped_count,
        'successful': successful_conversions,
        'failed': failed_conversions,
        'manifest_infos': manifest_infos,
    }


