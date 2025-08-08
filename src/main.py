import sys
import fitz
import json
import uuid
import hashlib
import tempfile
from pathlib import Path
from pypinyin import pinyin, Style
from iiif import IIIFStatic
from iiif_prezi3 import Manifest, Collection, config, KeyValueString
from config import Constants, PathConfig, IIIFConfig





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


def generate_iiif(
        images, pdf,
        collection_label,
        issue_number,
        metadata,
        manifest_label=Constants.DEFAULT_MANIFEST_LABEL,
        manifest_summary=Constants.DEFAULT_MANIFEST_SUMMARY,
        base_uri=Constants.DEFAULT_BASE_URI,
        base_image_uri=None,
        output_path=None,
        tile_size=Constants.DEFAULT_TILE_SIZE
):
    # 如果未指定输出路径，则使用默认输出目录
    if output_path is None:
        output_path = PathConfig.DEFAULT_OUTPUT_DIR
    if base_image_uri is None:
        base_image_uri = base_uri
    """
    使用 iiif-prezi3 生成 IIIF v3 Manifest，并集成 IIIFStatic 进行静态瓦片生成。

    这个函数会执行两个任务：
    1. 为每个输入图像生成 IIIF 图像瓦片和 info.json 文件。
    2. 生成一个引用这些图像的 manifest.json 文件。

    Args:
        images (list): Path 对象列表，指向源图像文件。
        pdf (str): 源 PDF 文件的路径，用于元数据。
        manifest_label (str): Manifest 的标签。
        manifest_summary (str): Manifest 的摘要。
        base_uri (str): 生成的 Manifest 和 Canvas 的基础 URI。
        base_image_uri (str): IIIF 图像服务的基础 URI。
        output_path (str): 保存生成的 IIIF 资源（图像和 manifest）的根目录。
        tile_size (int): IIIF 图像瓦片的大小。
    """
    # --- 1. 基础配置 ---
    # 为 iiif-prezi3 设置默认语言
    config.configs['helpers.auto_fields.AutoLang'].auto_lang = IIIFConfig.LANGUAGE

    # --- 1. 路径和URI配置 ---
    # 将报刊名称和期号转换为路径和URI安全的形式
    collection_slug = to_pinyin(collection_label)
    issue_slug = to_pinyin(issue_number)

    # 设置输出目录
    output_dir = Path(output_path)
    # 图片将保存到特定于期刊和期号的目录中
    image_dir = output_dir / PathConfig.IIIF_DIR_NAME / collection_slug / issue_slug / PathConfig.IMAGES_DIR_NAME
    # Manifest将保存到特定于期刊和期号的目录中
    manifest_dir = output_dir / PathConfig.IIIF_DIR_NAME / collection_slug / issue_slug
    image_dir.mkdir(parents=True, exist_ok=True)

    # 更新基础URI以包含报刊和期号，确保唯一性
    base_image_uri = f"{base_image_uri}/{collection_slug}/{issue_slug}/{PathConfig.IMAGES_DIR_NAME}"

    # --- 2. 配置 IIIFStatic 瓦片生成器 ---
    # 这是处理图像的部分
    try:
        tile_generator = IIIFStatic(
            dst=str(image_dir), # 图片保存的物理路径
            prefix=base_image_uri, # 图片服务的URI前缀
            tilesize=tile_size,
            api_version=IIIFConfig.API_VERSION,
            extras=IIIFConfig.THUMBNAIL_EXTRAS
        )
    except Exception as e:
        print(f"创建 IIIFStatic 时出错: {e}")
        return

    # --- 3. 创建 IIIF Presentation 3 Manifest ---
    # 这是处理元数据和结构的部分
    # --- 3. 创建 IIIF Presentation 3 Manifest ---
    # 根据PDF内容生成稳定的UUID作为Manifest ID
    hasher = hashlib.sha256()
    with open(pdf, 'rb') as f:
        buf = f.read()
        hasher.update(buf)
    # 根据PDF内容生成稳定的UUID，但这不直接用作ID，而是用于确保唯一性
    hasher = hashlib.sha256()
    with open(pdf, 'rb') as f:
        buf = f.read()
        hasher.update(buf)
    # manifest_id_uuid = uuid.uuid5(uuid.NAMESPACE_URL, hasher.hexdigest())

    # Manifest的ID必须是一个完整的、可解析的URI
    manifest_id = f"{base_uri}/{collection_slug}/{issue_slug}/{PathConfig.MANIFEST_FILENAME}"

    # 确保label格式符合IIIF v3规范：应该是字典格式
    if isinstance(manifest_label, str):
        label_dict = {IIIFConfig.LANGUAGE: [manifest_label]}
    else:
        label_dict = manifest_label
    
    # summary字段动态生成，与label保持一致
    summary_dict = label_dict
    
    manifest = Manifest(id=manifest_id, label=label_dict, summary=summary_dict)
    
    # 添加rights字段到manifest根级别
    manifest.rights = IIIFConfig.RIGHTS
    manifest.add_metadata(label="卷次", value=str(Path(pdf).name))

    # 添加用户自定义元数据
    if metadata:
        for item in metadata:
            if isinstance(item, dict):
                manifest.add_metadata(label=item.get('label', ''), value=item.get('value', ''))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                manifest.add_metadata(label=item[0], value=item[1])
    


    # --- 4. 遍历图像，生成瓦片并添加到 Manifest ---
    for idx, image_path in enumerate(images):
        image_id = image_path.stem
        print(f"处理图像 {idx + 1}/{len(images)}: {image_id}")

        # a. 生成该图像的 IIIF 瓦片和 info.json
        try:
            print(f"  - 正在生成图像瓦片...")
            tile_generator.generate(src=str(image_path), identifier=image_id)
        except PermissionError as e:
            # 保留您原来的权限错误处理
            if "1314" in str(e) or "特权" in str(e):
                print(f"  - 警告: 权限不足，跳过符号链接创建: {e}")
                print("    提示: 请尝试以管理员身份运行此脚本。")
                continue  # 跳过这个图像
            else:
                raise
        except Exception as e:
            print(f"  - 生成IIIF瓦片时出错: {e}")
            continue  # 跳过这个图像

        # b. 在 Manifest 中创建对应的 Canvas
        print(f"  - 正在创建 Canvas...")
        canvas_id = f"{base_uri}/canvas/{image_id}"
        image_service_id = f"{base_image_uri}/{image_id}"

        # 使用手动方式构建 Canvas，因为我们确切知道刚刚生成了什么
        canvas = manifest.make_canvas(id=canvas_id, label=f"Page {idx + 1}")

        # 从本地文件设置 Canvas 的尺寸，确保准确性
        canvas.set_hwd_from_file(str(image_path))

        # 创建指向刚刚生成的图像服务的注解 (Annotation)
        anno_page = canvas.add_image(
            image_url=f"{image_service_id}/full/max/0/default.jpg",
            anno_id=f"{canvas_id}/annotation/1",
            anno_page_id=f"{canvas_id}/page/1"
        )

        # 为图像资源添加 IIIF 图像服务描述
        image_body = anno_page.items[0].body
        image_body.make_service(
            id=image_service_id,
            type=IIIFConfig.IMAGE_SERVICE_TYPE,
            profile=IIIFConfig.IMAGE_SERVICE_LEVEL  # level0 是最基础、最通用的配置
        )
        
        # 为Canvas添加缩略图配置
        canvas.thumbnail = [{
            "id": f"{image_service_id}/full/90,/0/default.jpg",
            "type": "Image",
            "format": "image/jpeg",
            "service": [{
                "id": image_service_id,
                "type": Constants.IIIF_CONFIG["image_service_type"],
                "profile": Constants.IIIF_CONFIG["image_service_level"]
            }]
        }]

    # --- 5. 保存 Manifest 文件 ---
    # Manifest的保存路径直接在期刊目录下
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_file = manifest_dir / PathConfig.MANIFEST_FILENAME

    with open(manifest_file, "w", encoding="utf-8") as f:
        f.write(manifest.json(indent=2))

    print(f"\nIIIF Manifest and tiles generated successfully.")
    print(f"Manifest saved to: {manifest_file}")

    # 返回manifest的ID和label，用于更新集合
    # 从字典格式的label中提取字符串值
    if isinstance(manifest.label, dict) and IIIFConfig.LANGUAGE in manifest.label:
        label_value = manifest.label[IIIFConfig.LANGUAGE][0] if manifest.label[IIIFConfig.LANGUAGE] else ""
    else:
        label_value = str(manifest.label) if manifest.label else ""

    return {
        "id": manifest.id,
        "label": label_value
    }





def to_pinyin(text):
    """将文本转换为拼音字符串，用作URL slug"""
    return ''.join(item[0] for item in pinyin(text, style=Style.NORMAL))

def update_newspaper_collection(collection_path, collection_label, manifest_info, base_uri):
    """更新报纸的顶层Collection，添加新的Manifest。"""
    collection_slug = to_pinyin(collection_label)
    collection_id = f"{base_uri}/{collection_slug}/{PathConfig.COLLECTION_FILENAME}"
    
    # 调试信息：打印输入参数
    print(f"DEBUG: collection_path = {collection_path}")
    print(f"DEBUG: collection_label = {collection_label}")
    print(f"DEBUG: manifest_info = {manifest_info}")
    print(f"DEBUG: manifest_info type = {type(manifest_info)}")
    if isinstance(manifest_info, dict):
        for key, value in manifest_info.items():
            print(f"DEBUG: manifest_info['{key}'] = {value} (type: {type(value)})")
    print(f"DEBUG: base_uri = {base_uri}")

    if collection_path.exists():
        with open(collection_path, "r", encoding="utf-8") as f:
            try:
                collection_data = json.load(f)
                print(f"DEBUG: Loaded collection_data = {collection_data}")
                # 确保从JSON加载的数据是有效的Collection结构
                if 'id' not in collection_data or 'type' not in collection_data or collection_data['type'] != 'Collection':
                    print(f"Warning: {collection_path} is not a valid Collection. Re-initializing.")
                    collection = Collection(id=collection_id, label=collection_label)
                else:
                    collection = Collection(**collection_data)
                    print(f"DEBUG: Created Collection from existing data")
            except json.JSONDecodeError:
                print(f"Warning: Could not decode JSON from {collection_path}. Re-initializing.")
                collection = Collection(id=collection_id, label=collection_label)
    else:
        print(f"DEBUG: Creating new Collection")
        collection = Collection(id=collection_id, label=collection_label)

    # 检查Manifest是否已存在
    print(f"DEBUG: collection.items = {collection.items}")
    print(f"DEBUG: collection.items type = {type(collection.items)}")
    
    manifest_exists = any(hasattr(item, 'id') and item.id == manifest_info["id"] for item in collection.items)
    print(f"DEBUG: manifest_exists = {manifest_exists}")

    if not manifest_exists:
        # 创建一个Manifest引用对象并添加到Collection中
        print(f"DEBUG: Creating Manifest reference with id={manifest_info['id']}, label={manifest_info['label']}")
        print(f"DEBUG: manifest_info['id'] type = {type(manifest_info['id'])}")
        print(f"DEBUG: manifest_info['label'] type = {type(manifest_info['label'])}")
        
        try:
            # 确保label格式符合IIIF v3规范
            label_value = manifest_info["label"]
            if isinstance(label_value, str):
                label_dict = {IIIFConfig.LANGUAGE: [label_value]}
            else:
                label_dict = label_value
            
            manifest_ref = Manifest(id=manifest_info["id"], label=label_dict)
            print(f"DEBUG: Created manifest_ref = {manifest_ref}")
            print(f"DEBUG: manifest_ref.id = {manifest_ref.id}")
            print(f"DEBUG: manifest_ref.label = {manifest_ref.label}")
            
            collection.add_item(manifest_ref)
            print(f"Added manifest {manifest_info['id']} to collection {collection.id}")
        except Exception as e:
            print(f"ERROR: Failed to create or add manifest reference: {e}")
            print(f"ERROR: Exception type: {type(e)}")
            import traceback
            traceback.print_exc()
            raise
    else:
        print(f"Manifest {manifest_info['id']} already in collection {collection.id}")

    # 确保集合的保存目录存在
    collection_path.parent.mkdir(parents=True, exist_ok=True)
    with open(collection_path, "w", encoding="utf-8") as f:
        f.write(collection.json(indent=2))

def update_top_level_collection(output_dir, base_uri, newspaper_label):
    """创建或更新顶级集合，指向各个报刊的子集合"""
    top_level_collection_file = Path(output_dir) / PathConfig.IIIF_DIR_NAME / PathConfig.COLLECTION_FILENAME
    top_level_collection_id = f"{base_uri}/{PathConfig.COLLECTION_FILENAME}"

    if top_level_collection_file.exists():
        with open(top_level_collection_file, 'r', encoding='utf-8') as f:
            top_collection = Collection.parse_raw(f.read())
    else:
        top_collection = Collection(id=top_level_collection_id, label="所有报刊的集合")

    newspaper_slug = to_pinyin(newspaper_label)
    newspaper_collection_id = f"{base_uri}/{newspaper_slug}/{PathConfig.COLLECTION_FILENAME}"

    # 检查子集合是否已存在
    if not any(hasattr(item, 'id') and item.id == newspaper_collection_id for item in top_collection.items):
        # 创建一个子集合的引用并添加到顶级集合中
        sub_collection_ref = Collection(id=newspaper_collection_id, label=newspaper_label)
        top_collection.add_item(sub_collection_ref)

    with open(top_level_collection_file, 'w', encoding='utf-8') as f:
        f.write(top_collection.json(indent=2))
    print(f"已更新顶级集合: {top_level_collection_file}")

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
    print(f"输出文件位于: {Path('output').absolute()}")


if __name__ == "__main__":
    main()
