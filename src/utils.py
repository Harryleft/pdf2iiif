import json
import tempfile
from pathlib import Path
import re

import fitz
from iiif_prezi3 import Collection, Manifest
from pypinyin import pinyin, Style

from src.config import PathConfig, IIIFConfig


def to_pinyin(text):
    """将文本转换为拼音字符串，用作URL slug"""
    return "".join(item[0] for item in pinyin(text, style=Style.NORMAL))


def ensure_dirs(path):
    """确保目录存在，如果不存在则创建"""
    path = Path(path)
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    return path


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

        # 在保存之前对 items 做一次全量排序：按(卷,期)升序，无法解析者放末尾，以 id 作次级键
        try:
            def _get_label_texts(lbl):
                # 兼容多种标签结构：可能是带 value 属性的对象、dict 或字符串
                if hasattr(lbl, 'value'):
                    data = getattr(lbl, 'value')
                else:
                    data = lbl
                # 标准化为 dict 语言映射
                if isinstance(data, dict):
                    for lang in ['zh-CN', 'zh', 'en']:
                        if lang in data and isinstance(data[lang], list) and data[lang]:
                            return str(data[lang][0])
                    # 任取一个值
                    for v in data.values():
                        if isinstance(v, list) and v:
                            return str(v[0])
                elif isinstance(data, str):
                    return data
                return ""

            def _parse_vol_issue_from_label_text(text):
                m = re.search(r"第\s*(\d+)\s*卷\s*第\s*(\d+)\s*期", text)
                if not m:
                    return None
                try:
                    return int(m.group(1)), int(m.group(2))
                except Exception:
                    return None

            def _parse_vol_issue_from_id_text(id_text):
                m = re.search(r"di(\d+)juandi(\d+)qi", id_text)
                if not m:
                    return None
                try:
                    return int(m.group(1)), int(m.group(2))
                except Exception:
                    return None

            def _item_sort_key(item):
                item_id = getattr(item, 'id', '') or ''
                label_text = _get_label_texts(getattr(item, 'label', ''))
                vol_issue = _parse_vol_issue_from_label_text(label_text)
                if vol_issue is None:
                    vol_issue = _parse_vol_issue_from_id_text(item_id)
                if vol_issue is None:
                    return (float('inf'), float('inf'), item_id)
                vol, issue = vol_issue
                return (vol, issue, item_id)

            if getattr(collection, 'items', None):
                collection.items = sorted(list(collection.items), key=_item_sort_key)
        except Exception as sort_error:
            print(f"排序 Collection.items 失败，按原顺序保存: {sort_error}")

        collection_path.parent.mkdir(parents=True, exist_ok=True)
        with open(collection_path, "w", encoding="utf-8") as f:
            f.write(collection.json(indent=2))
        print(f"已更新集合: {collection_path}")

    except Exception as e:
        print(f"更新集合 {collection_id} 时出错: {e}")
        import traceback
        traceback.print_exc()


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
