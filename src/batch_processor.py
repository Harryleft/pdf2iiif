import concurrent.futures
from pathlib import Path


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

    logger.log_message(f"开始批处理转换，共找到 {len(pdf_files)} 个PDF文件")
    logger.log_message(f"跳过已处理: {skipped_count} 个文件")
    logger.log_message(f"待处理: {len(unprocessed_files)} 个文件")
    logger.log_message(f"最大并发数: {config.max_concurrent_jobs.get()}")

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

    with concurrent.futures.ThreadPoolExecutor(max_workers=config.max_concurrent_jobs.get()) as executor:
        future_to_pdf = {
            executor.submit(convert_single_pdf_cb, pdf_file, i + 1, len(unprocessed_files)): pdf_file
            for i, pdf_file in enumerate(unprocessed_files)
        }

        for future in concurrent.futures.as_completed(future_to_pdf):
            pdf_file = future_to_pdf[future]
            try:
                result = future.result()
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
            except Exception as e:
                failed_conversions += 1
                logger.log_message(f"✗ {pdf_file.name} 转换异常: {str(e)}")

    return {
        'pdf_files': pdf_files,
        'unprocessed_files': unprocessed_files,
        'skipped_count': skipped_count,
        'successful': successful_conversions,
        'failed': failed_conversions,
        'manifest_infos': manifest_infos,
    }


