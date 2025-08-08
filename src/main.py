import sys
import fitz
import json
import uuid
import hashlib
import tempfile
from pathlib import Path
from iiif_prezi3 import Manifest, Collection, config, KeyValueString
from config import Constants, PathConfig, IIIFConfig
from utils import to_pinyin
from iiif_generator import generate_iiif


def extract_images_from_pdf(pdf_path):
    """从PDF提取图像到临时目录"""
    doc = fitz.open(pdf_path)
    image_count = 0

    # 创建临时目录存储提取的图像
    temp_dir = Path(tempfile.mkdtemp(prefix="pdf2iiif_"))
    print(f"使用临时目录: {temp_dir}")
    
    images = []
    for i in range(len(doc)):
        page = i + 1
        print(f"extracting images from page {page}..")

        count_per_page = 1
        for img in doc.get_page_images(i):
            xref = img[0]
            image_data = doc.extract_image(xref)
            pix = fitz.Pixmap(image_data["image"])
            target_out = temp_dir / f"{image_count:02}.jpg"

            if pix.n - pix.alpha < 4:  # this is GRAY or RGB
                pix.save(target_out)
            else:  # CMYK: convert to RGB first
                pix = fitz.Pixmap(fitz.csRGB, pix)
                pix.save(target_out)
            pix = None

            images.append(target_out)

            count_per_page = count_per_page + 1
            image_count = image_count + 1

    print(f"finished extracting {image_count} images")
    return images




def _update_collection(collection_path, collection_id, collection_label, item_to_add):
    """
    通用函数，用于加载、更新和保存IIIF Collection。

    - 如果Collection文件存在，则加载它。如果文件无效，则重新初始化。
    - 如果文件不存在，则创建一个新的Collection。
    - 检查提供的 `item_to_add` 是否已存在于Collection中（基于ID）。
    - 如果不存在，则将其添加到Collection中。
    - 将更新后的Collection保存回文件。

    :param collection_path: Collection文件的路径 (Path object)。
    :param collection_id: Collection的ID。
    :param collection_label: Collection的标签。
    :param item_to_add: 要添加到Collection中的IIIF Prezi3对象 (Manifest or Collection)。
    """
    try:
        if collection_path.exists():
            with open(collection_path, "r", encoding="utf-8") as f:
                collection_data = json.load(f)
                if 'id' not in collection_data or 'type' not in collection_data or collection_data['type'] != 'Collection':
                    print(f"警告: {collection_path} 不是一个有效的Collection。将重新初始化。")
                    collection = Collection(id=collection_id, label=collection_label)
                else:
                    collection = Collection.parse_obj(collection_data)
        else:
            collection = Collection(id=collection_id, label=collection_label)

        item_exists = any(hasattr(item, 'id') and item.id == item_to_add.id for item in collection.items)

        if not item_exists:
            collection.add_item(item_to_add)
            item_label = getattr(item_to_add.label, 'value', item_to_add.label)
            coll_label = getattr(collection.label, 'value', collection.label)
            print(f"已将项目 '{item_label}' 添加到集合 '{coll_label}'")
        else:
            print(f"项目 {item_to_add.id} 已存在于集合 {collection.id} 中")

        collection_path.parent.mkdir(parents=True, exist_ok=True)
        with open(collection_path, "w", encoding="utf-8") as f:
            f.write(collection.json(indent=2))
        print(f"已更新集合: {collection_path}")

    except Exception as e:
        print(f"更新集合 {collection_id} 时出错: {e}")
        import traceback
        traceback.print_exc()


def update_newspaper_collection(collection_path, collection_label, manifest_info, base_uri):
    """更新报纸的顶层Collection，添加新的Manifest。"""
    collection_slug = to_pinyin(collection_label)
    collection_id = f"{base_uri}/{collection_slug}/{PathConfig.COLLECTION_FILENAME}"

    label_value = manifest_info["label"]
    label_dict = {IIIFConfig.LANGUAGE: [label_value]} if isinstance(label_value, str) else label_value

    manifest_ref = Manifest(id=manifest_info["id"], label=label_dict)
    
    _update_collection(
        collection_path=collection_path,
        collection_id=collection_id,
        collection_label=collection_label,
        item_to_add=manifest_ref
    )

def update_top_level_collection(output_dir, base_uri, newspaper_label):
    """创建或更新顶级集合，指向各个报刊的子集合"""
    top_level_collection_file = Path(output_dir) / PathConfig.IIIF_DIR_NAME / PathConfig.COLLECTION_FILENAME
    top_level_collection_id = f"{base_uri}/{PathConfig.COLLECTION_FILENAME}"
    
    newspaper_slug = to_pinyin(newspaper_label)
    newspaper_collection_id = f"{base_uri}/{newspaper_slug}/{PathConfig.COLLECTION_FILENAME}"
    
    sub_collection_ref = Collection(id=newspaper_collection_id, label=newspaper_label)

    _update_collection(
        collection_path=top_level_collection_file,
        collection_id=top_level_collection_id,
        collection_label="所有报刊的集合",
        item_to_add=sub_collection_ref
    )

def main():
    """主函数，支持命令行参数"""
    if len(sys.argv) < 2:
        print("用法: python main.py <pdf文件路径> [报刊名称] [期次号]")
        sys.exit(1)

    pdf_file = sys.argv[1]
    collection_label = sys.argv[2] if len(sys.argv) > 2 else "默认报刊"
    issue_number = sys.argv[3] if len(sys.argv) > 3 else "001"

    if not Path(pdf_file).exists():
        print(f"错误: 文件 {pdf_file} 不存在")
        sys.exit(1)

    print("开始处理...")


    print("从PDF提取图像...")
    images = extract_images_from_pdf(pdf_file)

    if not images:
        print("错误: 没有从PDF中提取到图像")
        sys.exit(1)

    print("生成IIIF清单...")
    manifest_info = generate_iiif(
        images=images,
        pdf=pdf_file,
        collection_label=collection_label,
        issue_number=issue_number,
        metadata=[],
        base_uri=Constants.get_base_uri(),
        base_image_uri=Constants.get_base_uri()
    )

    # 更新报纸Collection
    if manifest_info:
        print("更新报纸集合...")
        collection_slug = to_pinyin(collection_label)
        collection_path = Path(PathConfig.DEFAULT_OUTPUT_DIR) / PathConfig.IIIF_DIR_NAME / collection_slug / PathConfig.COLLECTION_FILENAME
        update_newspaper_collection(collection_path, collection_label, manifest_info, Constants.get_base_uri())
        
        print("更新顶级集合...")
        update_top_level_collection(Constants.DEFAULT_OUTPUT_DIR, Constants.get_base_uri(), collection_label)

    print("完成!")
    print(f"输出文件位于: {PathConfig.DEFAULT_OUTPUT_DIR}")


if __name__ == "__main__":
    main()
