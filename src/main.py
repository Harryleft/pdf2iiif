import sys
import fitz
# from iiif import IIIFStatic
# from pathlib import Path
# from iiif_prezi3 import Manifest, config, KeyValueString

from pathlib import Path
from iiif import IIIFStatic
from iiif_prezi3 import Manifest, config, KeyValueString
from config import Constants


# 默认路径，可以被GUI动态修改
extract_path = Path(f"{Constants.DEFAULT_OUTPUT_DIR}/images")
image_path = Path(f"{Constants.DEFAULT_OUTPUT_DIR}/iiif/images")
manifest_path = Path(f"{Constants.DEFAULT_OUTPUT_DIR}/iiif")


def ensure_dirs():
    """Construct output dirs"""
    extract_path.mkdir(parents=True, exist_ok=True)
    image_path.mkdir(parents=True, exist_ok=True)
    manifest_path.mkdir(parents=True, exist_ok=True)


def extract_images_from_pdf(pdf_path):
    """从PDF提取图像"""
    doc = fitz.open(pdf_path)
    image_count = 0

    images = []
    for i in range(len(doc)):
        page = i + 1
        print(f"extracting images from page {page}..")

        count_per_page = 1
        for img in doc.get_page_images(i):
            xref = img[0]
            image_data = doc.extract_image(xref)
            pix = fitz.Pixmap(image_data["image"])
            target_out = Path(extract_path, f"{image_count:02}.jpg")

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
        manifest_label=Constants.DEFAULT_MANIFEST_LABEL,
        manifest_summary=Constants.DEFAULT_MANIFEST_SUMMARY,
        base_uri=Constants.DEFAULT_BASE_URI,
        base_image_uri=Constants.DEFAULT_BASE_IMAGE_URI,
        output_path=None,
        tile_size=Constants.DEFAULT_TILE_SIZE):
    # 如果未指定输出路径，则使用全局变量中的路径
    if output_path is None:
        output_path = str(manifest_path.parent)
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
    config.configs['helpers.auto_fields.AutoLang'].auto_lang = "en"

    # 设置输出路径
    output_dir = Path(output_path)
    image_dir = output_dir / "images"
    manifest_dir = output_dir / "iiif"
    image_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    # --- 2. 配置 IIIFStatic 瓦片生成器 ---
    # 这是处理图像的部分
    try:
        # 我们明确指定 api_version 为 "3.0"
        tile_generator = IIIFStatic(
            dst=str(image_dir),
            prefix=base_image_uri,
            tilesize=tile_size,
            api_version="3.0"
        )
    except Exception as e:
        print(f"创建 IIIFStatic 时出错: {e}")
        return

    # --- 3. 创建 IIIF Presentation 3 Manifest ---
    # 这是处理元数据和结构的部分
    manifest_id = f"{base_uri}/manifest.json"
    manifest = Manifest(id=manifest_id, label=manifest_label,
                        summary=manifest_summary)
    manifest.add_metadata(label="Generated from", value=str(Path(pdf).name))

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
            type="ImageService3",
            profile="level0"  # level0 是最基础、最通用的配置
        )

    # --- 5. 保存 Manifest 文件 ---
    manifest_file = manifest_dir / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        f.write(manifest.json(indent=2))

    print(f"\n任务完成！")
    print(f"  - 图像瓦片已生成在: {image_dir}")
    print(f"  - Manifest 已保存至: {manifest_file}")


def update_output_paths(output_dir):
    """更新输出路径"""
    global extract_path, image_path, manifest_path
    output_base = Path(output_dir)
    extract_path = output_base / "images"
    image_path = output_base / "iiif" / "images"
    manifest_path = output_base / "iiif"


def main():
    """主函数，支持命令行参数"""
    if len(sys.argv) != 2:
        print("用法: python main.py <pdf文件路径>")
        print("或者直接运行 python gui.py 使用图形界面")
        sys.exit(1)

    pdf_file = sys.argv[1]
    if not Path(pdf_file).exists():
        print(f"错误: 文件 {pdf_file} 不存在")
        sys.exit(1)

    print("开始处理...")
    ensure_dirs()

    print("从PDF提取图像...")
    images = extract_images_from_pdf(pdf_file)

    if not images:
        print("错误: 没有从PDF中提取到图像")
        sys.exit(1)

    print("生成IIIF清单...")
    generate_iiif(images, pdf_file)

    print("完成!")
    print(f"输出文件位于: {Path('output').absolute()}")


if __name__ == "__main__":
    main()
