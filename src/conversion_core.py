from pathlib import Path
from src.utils import extract_images_from_pdf, to_pinyin
from src.config import PathConfig
from src.iiif_generator import generate_iiif


def extract_images(logger, pdf_path):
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
    try:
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
    if not use_external:
        return config.base_image_uri.get()
    cantaloupe_base = getattr(config, 'cantaloupe_base_url').get()
    ver_major = str(config.api_version.get()).split('.')[0]
    if not ver_major:
        ver_major = '3'
    return f"{cantaloupe_base}/iiif/{ver_major}"


def generate_manifest(logger, config, images, pdf, collection_label, issue_number, metadata, manifest_label, manifest_summary, base_image_uri, use_external):
    logger.log_message("生成IIIF清单和瓦片/服务...")
    return generate_iiif(
        images=images,
        pdf=pdf,
        collection_label=collection_label,
        issue_number=issue_number,
        metadata=metadata,
        manifest_label=manifest_label,
        manifest_summary=manifest_summary,
        base_uri=config.base_uri.get(),
        base_image_uri=base_image_uri,
        output_path=config.output_dir.get(),
        tile_size=config.tile_size.get(),
        use_external_image_server=use_external,
    )


def cleanup_temp(logger, temp_dir):
    if temp_dir and temp_dir.exists():
        try:
            import shutil
            shutil.rmtree(temp_dir)
            logger.log_message(f"已清理临时目录: {temp_dir}")
        except Exception as cleanup_error:
            logger.log_message(f"清理临时目录失败: {cleanup_error}")


