import json
import tempfile
import contextlib
import shutil
import threading
import os
from pathlib import Path
import re

# 条件导入fcntl模块（仅在Unix系统上可用）
try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False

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


@contextlib.contextmanager
def extract_images_from_pdf(pdf_path):
    """从PDF提取图像到临时目录的上下文管理器"""
    doc = None
    temp_dir = None
    
    try:
        # 打开PDF文档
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
                pix = None
                try:
                    pix = fitz.Pixmap(image_data["image"])
                    target_out = temp_dir / f"{image_count:02}.jpg"
                    
                    if pix.n - pix.alpha < 4:  # this is GRAY or RGB
                        pix.save(target_out)
                    else:  # CMYK: convert to RGB first
                        pix_rgb = fitz.Pixmap(fitz.csRGB, pix)
                        try:
                            pix_rgb.save(target_out)
                        finally:
                            if pix_rgb is not None:
                                pix_rgb = None
                    
                    # 验证图像是否成功保存
                    if target_out.exists() and target_out.stat().st_size > 0:
                        images.append(target_out)
                    else:
                        print(f"警告: 图像 {image_count:02} 保存失败")
                        
                finally:
                    if pix is not None:
                        pix = None
                
                count_per_page = count_per_page + 1
                image_count = image_count + 1
        
        print(f"finished extracting {image_count} images")
        yield images, temp_dir
        
    except Exception as e:
        print(f"提取图像时发生错误: {e}")
        import traceback
        traceback.print_exc()
        # 清理临时目录
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    finally:
        # 确保关闭PDF文档
        if doc is not None:
            doc.close()


def update_newspaper_collection(collection_path, collection_label, manifest_info, base_uri):
    """更新报纸的顶层Collection，添加新的Manifest。"""
    collection_slug = to_pinyin(collection_label)
    collection_id = f"{base_uri}/{PathConfig.MANIFEST_DIR_NAME}/{collection_slug}/{PathConfig.COLLECTION_FILENAME}"

    label_value = manifest_info["label"]
    label_dict = {IIIFConfig.LANGUAGE: [label_value]} if isinstance(label_value, str) else label_value

    manifest_ref = Manifest(id=manifest_info["id"], label=label_dict)

    _update_collection(
        collection_path=collection_path,
        collection_id=collection_id,
        collection_label=collection_label,
        item_to_add=manifest_ref
    )


# 全局锁，用于保护集合更新操作
_collection_locks = {}
_collection_locks_lock = threading.Lock()


def _get_collection_lock(collection_path):
    """获取特定集合路径的锁"""
    with _collection_locks_lock:
        if collection_path not in _collection_locks:
            _collection_locks[collection_path] = threading.Lock()
        return _collection_locks[collection_path]


def _update_collection_with_lock(collection_path, collection_id, collection_label, item_to_add):
    """带文件锁的线程安全集合更新"""
    lock = _get_collection_lock(str(collection_path))
    
    with lock:
        # 使用临时文件进行原子性更新
        temp_file = None
        try:
            # 确保目录存在
            collection_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 读取或创建集合
            if collection_path.exists():
                with open(collection_path, "r", encoding="utf-8") as f:
                    # 获取文件锁（仅Unix系统支持）
                    if HAS_FCNTL:
                        try:
                            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                        except (AttributeError, OSError):
                            pass
                    
                    collection_data = json.load(f)
                    if 'id' not in collection_data or 'type' not in collection_data or collection_data['type'] != 'Collection':
                        print(f"警告: {collection_path} 不是一个有效的Collection。将重新初始化。")
                        collection = Collection(id=collection_id, label=collection_label)
                    else:
                        collection = Collection.parse_obj(collection_data)
            else:
                collection = Collection(id=collection_id, label=collection_label)

            # 检查项目是否已存在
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

            # 使用临时文件进行原子性写入
            temp_file = collection_path.with_suffix('.tmp')
            with open(temp_file, "w", encoding="utf-8") as f:
                if HAS_FCNTL:
                    try:
                        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                    except (AttributeError, OSError):
                        pass
                f.write(collection.json(indent=2))
            
            # 原子性替换文件
            temp_file.replace(collection_path)
            print(f"已更新集合: {collection_path}")
            
        except Exception as e:
            # 清理临时文件
            if temp_file and temp_file.exists():
                temp_file.unlink()
            print(f"更新集合 {collection_id} 时出错: {e}")
            import traceback
            traceback.print_exc()
            raise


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
    # 使用线程安全的版本
    _update_collection_with_lock(collection_path, collection_id, collection_label, item_to_add)


def auto_discover_publications(output_dir, base_uri):
    """
    自动发现输出目录中的所有刊物
    
    :param output_dir: 输出目录路径
    :param base_uri: 基础URI
    :return: 发现的刊物列表，每个刊物包含(name, slug, collection_id)
    """
    manifests_dir = Path(output_dir) / PathConfig.IIIF_DIR_NAME / PathConfig.MANIFEST_DIR_NAME
    publications = []
    
    if not manifests_dir.exists():
        print(f"警告: manifests目录不存在: {manifests_dir}")
        return publications
    
    print(f"扫描刊物目录: {manifests_dir}")
    
    # 扫描manifests目录下的所有子目录
    for item in manifests_dir.iterdir():
        if item.is_dir():
            # 检查是否包含collection.json文件
            collection_file = item / PathConfig.COLLECTION_FILENAME
            if collection_file.exists():
                try:
                    # 读取collection文件获取刊物名称
                    with open(collection_file, 'r', encoding='utf-8') as f:
                        collection_data = json.load(f)
                    
                    # 提取刊物名称
                    label = collection_data.get('label', {})
                    if isinstance(label, dict):
                        publication_name = label.get('zh', [item.name])[0]
                    else:
                        publication_name = str(label) if label else item.name
                    
                    # 生成slug和collection_id
                    slug = item.name
                    collection_id = f"{base_uri}/{PathConfig.IIIF_DIR_NAME}/{PathConfig.MANIFEST_DIR_NAME}/{slug}/{PathConfig.COLLECTION_FILENAME}"
                    
                    publications.append({
                        'name': publication_name,
                        'slug': slug,
                        'collection_id': collection_id,
                        'path': collection_file
                    })
                    
                    print(f"发现刊物: {publication_name} ({slug})")
                    
                except Exception as e:
                    print(f"读取刊物collection失败 {collection_file}: {e}")
                    continue
    
    print(f"总共发现 {len(publications)} 个刊物")
    return publications


def update_top_level_collection(output_dir, base_uri, newspaper_label=None, auto_discover=False):
    """
    创建或更新顶级集合，指向各个报刊的子集合
    
    :param output_dir: 输出目录路径
    :param base_uri: 基础URI
    :param newspaper_label: 报刊标签（单个报刊添加时使用，可选）
    :param auto_discover: 是否自动发现所有刊物
    """
    top_level_collection_file = Path(output_dir) / PathConfig.IIIF_DIR_NAME / PathConfig.MANIFEST_DIR_NAME / PathConfig.COLLECTION_FILENAME
    top_level_collection_id = f"{base_uri}/{PathConfig.IIIF_DIR_NAME}/{PathConfig.MANIFEST_DIR_NAME}/{PathConfig.COLLECTION_FILENAME}"
    
    print(f"更新顶级集合: {top_level_collection_file}")
    
    if auto_discover:
        # 自动发现模式：扫描所有刊物并重建顶级集合
        publications = auto_discover_publications(output_dir, base_uri)
        
        if not publications:
            print("警告: 未发现任何刊物，跳过顶级集合更新")
            return
        
        # 创建简化的顶层collection
        top_collection = Collection(
            id=top_level_collection_id,
            label={"zh": ["期刊刊物集合"]}
        )
        
        # 添加所有刊物
        for pub in publications:
            sub_collection_ref = Collection(
                id=pub['collection_id'],
                label={"zh": [pub['name']]}
            )
            top_collection.items.append(sub_collection_ref)
        
        # 保存顶级collection
        _save_collection_directly(top_level_collection_file, top_collection)
        print(f"顶级集合已更新，包含 {len(publications)} 个刊物")
        
    else:
        # 传统模式：添加单个刊物（向后兼容）
        if not newspaper_label:
            print("错误: 传统模式需要提供newspaper_label参数")
            return
        
        newspaper_slug = to_pinyin(newspaper_label)
        newspaper_collection_id = f"{base_uri}/{PathConfig.IIIF_DIR_NAME}/{PathConfig.MANIFEST_DIR_NAME}/{newspaper_slug}/{PathConfig.COLLECTION_FILENAME}"
        
        sub_collection_ref = Collection(id=newspaper_collection_id, label={"zh": [newspaper_label]})
        
        _update_collection(
            collection_path=top_level_collection_file,
            collection_id=top_level_collection_id,
            collection_label="期刊刊物集合",
            item_to_add=sub_collection_ref
        )


def _save_collection_directly(collection_path, collection):
    """
    直接保存Collection到文件，用于重建整个集合
    
    :param collection_path: Collection文件路径
    :param collection: Collection对象
    """
    temp_file = None
    try:
        # 确保目录存在
        collection_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 使用临时文件进行原子性写入
        temp_file = collection_path.with_suffix('.tmp')
        with open(temp_file, "w", encoding="utf-8") as f:
            if HAS_FCNTL:
                try:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                except (AttributeError, OSError):
                    pass
            f.write(collection.json(indent=2))
        
        # 原子性替换文件
        temp_file.replace(collection_path)
        print(f"已保存集合: {collection_path}")
        
    except Exception as e:
        # 清理临时文件
        if temp_file and temp_file.exists():
            temp_file.unlink()
        print(f"保存集合时出错: {e}")
        import traceback
        traceback.print_exc()
        raise
