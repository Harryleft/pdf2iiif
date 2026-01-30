import sys
from pathlib import Path
from config import Constants, PathConfig
from src.utils import extract_images_from_pdf, update_newspaper_collection, \
    update_top_level_collection
from utils import to_pinyin
from iiif_generator import generate_iiif


def main():
    """主函数，支持命令行参数"""
    if len(sys.argv) < 2:
        print("用法: python main.py <pdf文件路径> [报刊名称] [期次号] [--batch]")
        print("  --batch: 批处理模式，直接复制图片而不生成IIIF瓦片")
        sys.exit(1)

    pdf_file = sys.argv[1]
    collection_label = sys.argv[2] if len(sys.argv) > 2 else "默认报刊"
    issue_number = sys.argv[3] if len(sys.argv) > 3 else "001"
    
    # 检查是否启用批处理模式
    batch_mode = "--batch" in sys.argv

    if not Path(pdf_file).exists():
        print(f"错误: 文件 {pdf_file} 不存在")
        sys.exit(1)

    print("开始处理...")
    
    if batch_mode:
        print("批处理模式：将直接复制图片，不生成IIIF瓦片")
    else:
        print("标准模式：将生成IIIF瓦片")

    print("从PDF提取图像...")
    try:
        with extract_images_from_pdf(pdf_file) as (images, temp_dir):
            if not images:
                print("错误: 没有从PDF中提取到图像")
                sys.exit(1)
    except Exception as e:
        print(f"错误: 提取图像时发生错误: {e}")
        sys.exit(1)

    print("生成IIIF清单...")
    manifest_info = generate_iiif(
        images=images,
        pdf=pdf_file,
        collection_label=collection_label,
        issue_number=issue_number,
        metadata=[],
        base_uri=Constants.get_base_uri(),
        base_image_uri=Constants.get_base_uri(),
        batch_mode=batch_mode
    )

    # 更新报纸Collection
    if manifest_info:
        print("更新报纸集合...")
        collection_slug = to_pinyin(collection_label)
        collection_path = Path(PathConfig.DEFAULT_OUTPUT_DIR) / PathConfig.IIIF_DIR_NAME / collection_slug / PathConfig.COLLECTION_FILENAME
        update_newspaper_collection(collection_path, collection_label, manifest_info, Constants.get_base_uri())
        
        print("更新顶级集合...")
        update_top_level_collection(PathConfig.DEFAULT_OUTPUT_DIR, Constants.get_base_uri(), collection_label)
        
        print("自动发现并更新顶级集合...")
        update_top_level_collection(PathConfig.DEFAULT_OUTPUT_DIR, Constants.get_base_uri(), auto_discover=True)

    print("完成!")
    print(f"输出文件位于: {PathConfig.DEFAULT_OUTPUT_DIR}")


if __name__ == "__main__":
    main()
