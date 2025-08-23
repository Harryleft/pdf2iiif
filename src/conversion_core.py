from pathlib import Path
from src.utils import extract_images_from_pdf, to_pinyin
from src.config import PathConfig
from src.iiif_generator import generate_iiif


def extract_images(logger, pdf_path):
    """从PDF文件中提取图像
    
    业务目标: 将PDF转换为图像序列，为IIIF瓦片生成做准备
    技术选择: 使用上下文管理器确保资源正确清理
    错误处理: 捕获提取过程中的异常，确保流程稳定
    """
    logger.log_message("从PDF提取图像...")
    try:
        with extract_images_from_pdf(pdf_path) as (images, temp_dir):
            if not images:
                logger.log_message("警告: 没有从PDF中提取到图像")
                return [], None
            logger.log_message(f"成功提取 {len(images)} 个图像")
            return images, temp_dir
    except Exception as e:
        logger.log_message(f"提取图像时发生错误: {e}")
        return [], None


def persist_if_external(logger, config, images, collection_label, issue_number):
    """在外部图像服务器模式下持久化图像文件
    
    业务背景: 当使用外部图像服务器（如Cantaloupe）时，需要将提取的图像持久化存储
    存储策略: 使用拼音转换的目录结构，确保URL兼容性
    技术考虑: 复制而非移动图像，保留原始文件用于后续处理
    """
    try:
        # 使用拼音转换确保URL兼容性和国际化支持
        collection_slug = to_pinyin(collection_label)
        issue_slug = to_pinyin(issue_number)
        raw_root = Path(config.output_dir.get()) / PathConfig.RAW_IMAGES_DIR_NAME / collection_slug / issue_slug
        raw_root.mkdir(parents=True, exist_ok=True)
        logger.log_message(f"外部图像服务器模式：持久化拆分图像到 {raw_root}")
        import shutil
        persisted_images = []
        for img in images:
            target = raw_root / img.name
            shutil.copy2(img, target)
            persisted_images.append(target)
        return True, persisted_images
    except Exception as persist_error:
        logger.log_message(f"持久化拆分图像失败: {persist_error}")
        return False, []


def compute_base_image_uri(config, use_external):
    """计算基础图像URI
    
    业务策略: 根据图像服务器模式选择不同的URI构建方式
    内置模式: 使用本地文件路径
    外部模式: 使用Cantaloupe等外部图像服务器的API路径
    标准兼容: 确保URI符合IIIF Image API规范
    """
    if not use_external:
        return config.base_image_uri.get()
    cantaloupe_base = getattr(config, 'cantaloupe_base_url').get()
    ver_major = str(config.api_version.get()).split('.')[0]
    if not ver_major:
        ver_major = '3'
    return f"{cantaloupe_base}/iiif/{ver_major}"


def generate_manifest(logger, config, images, pdf, collection_label, issue_number, metadata, manifest_label, manifest_summary, base_image_uri, use_external):
    """生成IIIF清单文件和图像瓦片
    
    业务目标: 创建符合IIIF标准的数字资源，支持各种IIIF查看器
    技术流程:
    1. 生成多级图像瓦片，支持动态缩放
    2. 创建清单文件，描述资源的元数据和结构
    3. 支持内部和外部图像服务器两种模式
    
    业务价值: 使PDF内容可以通过Web浏览器进行高质量浏览和交互
    """
    logger.log_message("生成IIIF清单和瓦片/服务...")
    return generate_iiif(images=images, pdf=pdf,
                         collection_label=collection_label,
                         issue_number=issue_number, metadata=metadata,
                         manifest_label=manifest_label,
                         manifest_summary=manifest_summary,
                         base_uri=config.base_uri.get(),
                         base_image_uri=base_image_uri,
                         output_path=config.output_dir.get(),
                         tile_size=config.tile_size.get(),
                         use_external_image_server=use_external)


def cleanup_temp(logger, temp_dir):
    """清理临时目录和文件
    
    业务目标: 释放磁盘空间，避免临时文件积累
    资源管理: 确保PDF转换过程中产生的临时文件被正确清理
    错误处理: 即使清理失败也不影响主要转换流程
    """
    if temp_dir and temp_dir.exists():
        try:
            import shutil
            shutil.rmtree(temp_dir)
            logger.log_message(f"已清理临时目录: {temp_dir}")
        except Exception as cleanup_error:
            logger.log_message(f"清理临时目录失败: {cleanup_error}")


