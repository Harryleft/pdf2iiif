from pathlib import Path
from urllib.parse import quote

from PIL import Image
from iiif import IIIFStatic
from iiif_prezi3 import config

from src.config import PathConfig, IIIFConfig
from src.manifest import ManifestFieldManager
from src.utils import to_pinyin


def _get_iiif_paths(output_path, base_uri, collection_label, issue_number,
                    base_image_uri_prefix=None, external_mode=False):
    """计算所有IIIF相关的路径和URI。"""
    if base_image_uri_prefix is None:
        base_image_uri_prefix = base_uri

    collection_slug = to_pinyin(collection_label)
    issue_slug = to_pinyin(issue_number)

    output_dir = Path(output_path)
    # 新的分离路径结构
    image_dir = output_dir / PathConfig.IIIF_DIR_NAME / PathConfig.IMAGES_DIR_NAME / collection_slug / issue_slug
    manifest_dir = output_dir / PathConfig.IIIF_DIR_NAME / PathConfig.MANIFEST_DIR_NAME / collection_slug / issue_slug

    if external_mode:
        # 外部模式下 base_image_uri 表示图像 API 的根：{cantaloupe}/iiif/{ver_major}
        base_image_uri = f"{base_image_uri_prefix}"
    else:
        # 修改为与服务器匹配的格式，移除IMAGES_DIR_NAME前缀
        base_image_uri = f"{base_image_uri_prefix}/{collection_slug}/{issue_slug}"
    manifest_id = f"{base_uri}/{PathConfig.MANIFEST_DIR_NAME}/{collection_slug}/{issue_slug}/{PathConfig.MANIFEST_FILENAME}"
    manifest_file = manifest_dir / PathConfig.MANIFEST_FILENAME

    return {
        "image_dir": image_dir,
        "manifest_dir": manifest_dir,
        "base_image_uri": base_image_uri,
        "manifest_id": manifest_id,
        "manifest_file": manifest_file
    }


def _copy_images_for_batch(images, image_dir):
    """批处理模式：直接复制图片文件，不生成瓦片。"""
    import shutil
    
    image_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        for image_path in images:
            print(f"复制图片 {image_path.name}...")
            target_path = image_dir / image_path.name
            shutil.copy2(image_path, target_path)
            
            # 验证复制是否成功
            if target_path.exists() and target_path.stat().st_size > 0:
                print(f"  - 成功复制: {image_path.name}")
            else:
                print(f"  - 复制失败: {image_path.name}")
                return False
                
        print(f"批处理模式完成，共复制 {len(images)} 个图片文件")
        return True
        
    except Exception as e:
        print(f"复制图片时出错: {e}")
        return False


def _generate_image_tiles(images, image_dir, base_image_uri, tile_size):
    """使用IIIFStatic生成图像瓦片。"""
    image_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取Manifest字段管理器
    field_manager = ManifestFieldManager()
    
    try:
        tile_generator = IIIFStatic(
            dst=str(image_dir),
            prefix=base_image_uri,
            tilesize=tile_size,
            api_version=field_manager.API_VERSION,
            extras=field_manager.THUMBNAIL_EXTRAS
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
    """使用ManifestFieldManager创建一个完整的IIIF Manifest对象。"""
    # 创建Manifest字段管理器
    field_manager = ManifestFieldManager()
    
    # 使用管理器创建Manifest
    manifest = field_manager.create_manifest(
        manifest_id=manifest_id,
        label=label,
        summary=summary,
        pdf_path=pdf_path,
        metadata=metadata
    )
    
    return manifest


def _add_canvases_to_manifest(manifest, images, base_uri, base_image_uri,
                              tile_size, include_filename_extension=False,
                              external_mode=False, batch_mode=False,
                              collection_label=None,
                              issue_number=None):
    """向Manifest添加Canvases，每个Canvas代表一个图像。
    
    Args:
        batch_mode: 批处理模式，为True时使用静态图片URL而不生成IIIF服务
    """
    for idx, image_path in enumerate(images):
        canvas_image_id = image_path.stem
        service_image_id = image_path.name if include_filename_extension else image_path.stem
        print(f"为图像 {canvas_image_id} 创建Canvas...")

        canvas_id = f"{base_uri}/canvas/{canvas_image_id}"
        if external_mode and collection_label and issue_number:
            collection_slug = to_pinyin(collection_label)
            issue_slug = to_pinyin(issue_number)
            identifier = f"{collection_slug}/{issue_slug}/{service_image_id}"
            encoded_identifier = quote(identifier, safe='%2F')  # 保留斜杠的编码
            image_service_id = f"{base_image_uri}/{encoded_identifier}"
        else:
            image_service_id = f"{base_image_uri}/{service_image_id}"

        canvas = manifest.make_canvas(id=canvas_id, label=f"Page {idx + 1}")

        # 批处理模式下使用静态图片URL，否则使用IIIF服务URL
        if batch_mode:
            # 批处理模式：直接引用静态图片文件
            image_url = f"{image_service_id}.jpg"
            thumbnail_url = image_url
            
            # 获取图片尺寸用于Canvas
            with Image.open(image_path) as img:
                canvas.width = img.width
                canvas.height = img.height
            
            anno_page = canvas.add_image(
                image_url=image_url,
                anno_id=f"{canvas_id}/annotation/1",
                anno_page_id=f"{canvas_id}/page/1"
            )
            
            # 批处理模式下不添加IIIF服务，使用静态图片
            canvas.thumbnail = [{
                "id": thumbnail_url,
                "type": "Image",
                "format": "image/jpeg"
            }]
        else:
            # 正常模式：使用IIIF服务
            anno_page = canvas.add_image(
                image_url=f"{image_service_id}/full/max/0/default.jpg",
                anno_id=f"{canvas_id}/annotation/1",
                anno_page_id=f"{canvas_id}/page/1"
            )

            image_body = anno_page.items[0].body
            # 获取Manifest字段管理器
            field_manager = ManifestFieldManager()
            
            image_body.make_service(
                id=image_service_id,
                type=field_manager.IMAGE_SERVICE_TYPE,
                profile=field_manager.IMAGE_SERVICE_LEVEL
            )

            canvas.thumbnail = [{
                "id": f"{image_service_id}/full/90,/0/default.jpg",
                "type": "Image",
                "format": "image/jpeg",
                "service": [{
                    "id": image_service_id,
                    "type": field_manager.IMAGE_SERVICE_TYPE,
                    "profile": field_manager.IMAGE_SERVICE_LEVEL
                }]
            }]


def generate_iiif(
        images, pdf,
        collection_label,
        issue_number,
        metadata,
        manifest_label=None,
        manifest_summary=None,
        base_uri=None,
        base_image_uri=None,
        output_path=None,
        tile_size=None,
        use_external_image_server=False,
        batch_mode=True
):
    """
    生成IIIF资源，包括图像瓦片和Manifest文件。
    此函数编排了路径计算、瓦片生成和Manifest构建等步骤。
    
    Args:
        batch_mode: 批处理模式，为True时直接复制图片而不生成IIIF瓦片
    """
    # --- 1. 基础配置 ---
    field_manager = ManifestFieldManager()
    
    # 设置默认值
    if manifest_label is None:
        manifest_label = field_manager.DEFAULT_MANIFEST_LABEL
    if manifest_summary is None:
        manifest_summary = field_manager.DEFAULT_MANIFEST_SUMMARY
    if tile_size is None:
        tile_size = 512  # 保持原有默认值
    
    config.configs[
        'helpers.auto_fields.AutoLang'].auto_lang = field_manager.LANGUAGE

    if output_path is None:
        output_path = PathConfig.DEFAULT_OUTPUT_DIR

    # --- 2. 路径和URI计算 ---
    paths = _get_iiif_paths(output_path, base_uri, collection_label,
                            issue_number, base_image_uri, external_mode=use_external_image_server)

    # --- 3. 处理图像 ---
    if not use_external_image_server:
        if batch_mode:
            print("批处理模式：直接复制图片，不生成瓦片...")
            if not _copy_images_for_batch(images, paths["image_dir"]):
                print("错误：图片复制失败。")
                return None
        else:
            print("开始生成图像瓦片...")
            if not _generate_image_tiles(images, paths["image_dir"],
                                         paths["base_image_uri"], tile_size):
                print("错误：图像瓦片生成失败。")
                return None
    else:
        print("外部图像服务器模式：跳过图像处理")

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
        batch_mode=batch_mode,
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
