import json
from pathlib import Path
from iiif import IIIFStatic
from iiif_prezi3 import Manifest, config
from src.config import Constants, PathConfig, IIIFConfig
from src.utils import to_pinyin
import math
from PIL import Image
from urllib.parse import quote


def _get_iiif_paths(output_path, base_uri, collection_label, issue_number,
                    base_image_uri_prefix=None, external_mode=False):
    """计算所有IIIF相关的路径和URI。"""
    if base_image_uri_prefix is None:
        base_image_uri_prefix = base_uri

    collection_slug = to_pinyin(collection_label)
    issue_slug = to_pinyin(issue_number)

    output_dir = Path(output_path)
    image_dir = output_dir / PathConfig.IIIF_DIR_NAME / collection_slug / issue_slug / PathConfig.IMAGES_DIR_NAME
    manifest_dir = output_dir / PathConfig.IIIF_DIR_NAME / collection_slug / issue_slug

    if external_mode:
        # 外部模式下 base_image_uri 表示图像 API 的根：{cantaloupe}/iiif/{ver_major}
        base_image_uri = f"{base_image_uri_prefix}"
    else:
        base_image_uri = f"{base_image_uri_prefix}/{collection_slug}/{issue_slug}/{PathConfig.IMAGES_DIR_NAME}"
    manifest_id = f"{base_uri}/{collection_slug}/{issue_slug}/{PathConfig.MANIFEST_FILENAME}"
    manifest_file = manifest_dir / PathConfig.MANIFEST_FILENAME

    return {
        "image_dir": image_dir,
        "manifest_dir": manifest_dir,
        "base_image_uri": base_image_uri,
        "manifest_id": manifest_id,
        "manifest_file": manifest_file
    }


def _generate_image_tiles(images, image_dir, base_image_uri, tile_size):
    """使用IIIFStatic生成图像瓦片。"""
    image_dir.mkdir(parents=True, exist_ok=True)
    try:
        tile_generator = IIIFStatic(
            dst=str(image_dir),
            prefix=base_image_uri,
            tilesize=tile_size,
            api_version=IIIFConfig.API_VERSION,
            extras=IIIFConfig.THUMBNAIL_EXTRAS
        )
    except Exception as e:
        print(f"创建 IIIFStatic 时出错: {e}")
        return False

    for image_path in images:
        image_id = image_path.stem
        print(f"为图像 {image_id} 生成瓦片...")
        try:
            tile_generator.generate(src=str(image_path), identifier=image_id)
        except PermissionError as e:
            if "1314" in str(e) or "特权" in str(e):
                print(f"  - 警告: 权限不足，跳过符号链接创建: {e}")
                print("    提示: 请尝试以管理员身份运行此脚本。")
                continue
            else:
                raise
        except Exception as e:
            print(f"  - 生成IIIF瓦片时出错: {e}")
            continue
    return True


def _create_manifest(manifest_id, label, summary, pdf_path, metadata):
    """创建一个基本的IIIF Manifest对象并填充元数据。"""
    if isinstance(label, str):
        label_dict = {IIIFConfig.LANGUAGE: [label]}
    else:
        label_dict = label

    manifest = Manifest(id=manifest_id, label=label_dict)
    
    # 设置许可证
    manifest.license = IIIFConfig.LICENSE
    
    # 设置提供者信息
    manifest.requiredStatement = IIIFConfig.REQUIRED_STATEMENT
    
    # 设置阅读行为
    manifest.behavior = IIIFConfig.BEHAVIOR
    
    # 设置阅读方向
    manifest.viewingDirection = IIIFConfig.VIEWING_DIRECTION

    # 设置提供者
    manifest.provider = IIIFConfig.PROVIDER

    # 设置参考链接
    manifest.seeAlso = IIIFConfig.SEE_ALSO
    
    # 添加卷/期元数据
    pdf_name = Path(pdf_path).stem
    manifest.add_metadata(label="卷/期", value=pdf_name)

    if metadata:
        for item in metadata:
            if isinstance(item, dict):
                manifest.add_metadata(label=item.get('label', ''),
                                      value=item.get('value', ''))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                manifest.add_metadata(label=item[0], value=item[1])

    return manifest


def _add_canvases_to_manifest(manifest, images, base_uri, base_image_uri,
                              tile_size, include_filename_extension=False,
                              external_mode=False,
                              collection_label=None,
                              issue_number=None):
    """向Manifest添加Canvases，每个Canvas代表一个图像。"""
    for idx, image_path in enumerate(images):
        canvas_image_id = image_path.stem
        service_image_id = image_path.name if include_filename_extension else image_path.stem
        print(f"为图像 {canvas_image_id} 创建Canvas...")

        canvas_id = f"{base_uri}/canvas/{canvas_image_id}"
        if external_mode and collection_label and issue_number:
            collection_slug = to_pinyin(collection_label)
            issue_slug = to_pinyin(issue_number)
            identifier = f"{collection_slug}/{issue_slug}/{service_image_id}"
            encoded_identifier = quote(identifier, safe='')
            image_service_id = f"{base_image_uri}/{encoded_identifier}"
        else:
            image_service_id = f"{base_image_uri}/{service_image_id}"

        canvas = manifest.make_canvas(id=canvas_id, label=f"Page {idx + 1}")

        # --- 修复取整误差的关键代码 ---
        # with Image.open(image_path) as img:
        #     original_width, original_height = img.size

        # 检查图像宽度是否大于瓦片尺寸，只有在这种情况下才会发生缩放和取整问题
        # if original_width > tile_size:
        #     # 模拟服务器端（iiif-static）向上取整的行为，计算出瓦片的高度
        #     server_tile_height = math.ceil(
        #         original_height * tile_size / original_width)
        #     # 根据服务器端瓦片的宽高比，反推出一个修正过的、能让客户端计算正确的Manifest高度
        #     # 将 math.ceil 改为 math.floor，避免边缘瓦片的404错误
        #     manifest_height = math.floor(
        #         original_width * server_tile_height / tile_size)
        #
        #     canvas.width = original_width
        #     canvas.height = int(manifest_height)
        # else:
        #     # 如果图像本身就小于瓦片尺寸，则不存在缩放问题，直接使用原始尺寸
        #     canvas.width = original_width
        #     canvas.height = original_height
        # --- 修复结束 ---

        anno_page = canvas.add_image(
            image_url=f"{image_service_id}/full/max/0/default.jpg",
            anno_id=f"{canvas_id}/annotation/1",
            anno_page_id=f"{canvas_id}/page/1"
        )

        image_body = anno_page.items[0].body
        image_body.make_service(
            id=image_service_id,
            type=IIIFConfig.IMAGE_SERVICE_TYPE,
            profile=IIIFConfig.IMAGE_SERVICE_LEVEL
        )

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
        tile_size=Constants.DEFAULT_TILE_SIZE,
        use_external_image_server=False
):
    """
    生成IIIF资源，包括图像瓦片和Manifest文件。
    此函数编排了路径计算、瓦片生成和Manifest构建等步骤。
    """
    # --- 1. 基础配置 ---
    config.configs[
        'helpers.auto_fields.AutoLang'].auto_lang = IIIFConfig.LANGUAGE

    if output_path is None:
        output_path = PathConfig.DEFAULT_OUTPUT_DIR

    # --- 2. 路径和URI计算 ---
    paths = _get_iiif_paths(output_path, base_uri, collection_label,
                            issue_number, base_image_uri, external_mode=use_external_image_server)

    # --- 3. 生成图像瓦片 ---
    if not use_external_image_server:
        print("开始生成图像瓦片...")
        if not _generate_image_tiles(images, paths["image_dir"],
                                     paths["base_image_uri"], tile_size):
            print("错误：图像瓦片生成失败。")
            return None
    else:
        print("外部图像服务器模式：跳过图像瓦片生成")

    # --- 4. 创建Manifest并添加内容 ---
    print("开始创建IIIF Manifest...")
    manifest = _create_manifest(paths["manifest_id"], manifest_label,
                                manifest_summary, pdf, metadata)
    _add_canvases_to_manifest(
        manifest,
        images,
        base_uri,
        paths["base_image_uri"],
        tile_size,
        include_filename_extension=use_external_image_server,
        external_mode=use_external_image_server,
        collection_label=collection_label,
        issue_number=issue_number,
    )

    # --- 5. 保存 Manifest 文件 ---
    paths["manifest_dir"].mkdir(parents=True, exist_ok=True)
    manifest_file = paths["manifest_file"]
    with open(manifest_file, "w", encoding="utf-8") as f:
        f.write(manifest.json(indent=2))

    print(f"\nIIIF Manifest and tiles generated successfully.")
    print(f"Manifest saved to: {manifest_file}")

    # --- 6. 返回结果 ---
    if isinstance(manifest.label,
                  dict) and IIIFConfig.LANGUAGE in manifest.label:
        label_value = manifest.label[IIIFConfig.LANGUAGE][0] if manifest.label[
            IIIFConfig.LANGUAGE] else ""
    else:
        label_value = str(manifest.label) if manifest.label else ""

    return {
        "id": manifest.id,
        "label": label_value
    }
