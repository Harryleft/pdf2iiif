# -*- coding: utf-8 -*-
"""
CLI适配器

提供命令行界面适配器。
"""

import sys
from pathlib import Path
from typing import List, Optional

from ..core.config import PathConfig, Constants
from ..core.pdf import extract_images_from_pdf
from ..core.iiif import ManifestBuilder
from ..core.collection import CollectionUpdater
from ..infrastructure.i18n.pinyin import to_pinyin


class CLIAdapter:
    """命令行适配器

    业务目标: 提供命令行界面访问核心业务功能
    设计原则: 简洁直观，支持脚本化操作
    """

    def __init__(self):
        """初始化CLI适配器"""
        from ..core.config import IIIFConfig
        self.iiif_config = IIIFConfig()
        self.manifest_builder = ManifestBuilder(self.iiif_config)
        self.collection_updater = CollectionUpdater()

    def convert(
        self,
        pdf_file: str,
        collection_label: str = "默认报刊",
        issue_number: str = "001",
        batch_mode: bool = True
    ) -> bool:
        """
        转换PDF文件

        Args:
            pdf_file: PDF文件路径
            collection_label: 集合标签
            issue_number: 期号
            batch_mode: 是否为批处理模式

        Returns:
            是否成功
        """
        if not Path(pdf_file).exists():
            print(f"错误: 文件 {pdf_file} 不存在")
            return False

        print("开始处理...")

        if batch_mode:
            print("批处理模式：将直接复制图片，不生成IIIF瓦片")
        else:
            print("标准模式：将生成IIIF瓦片")

        # 提取图像
        print("从PDF提取图像...")
        try:
            with extract_images_from_pdf(pdf_file) as (images, temp_dir):
                if not images:
                    print("错误: 没有从PDF中提取到图像")
                    return False
        except Exception as e:
            print(f"错误: 提取图像时发生错误: {e}")
            return False

        # 生成IIIF清单
        print("生成IIIF清单...")
        manifest_info = self.manifest_builder.generate_iiif(
            images=images,
            pdf=pdf_file,
            collection_label=collection_label,
            issue_number=issue_number,
            metadata=[],
            base_uri=Constants.get_base_uri(),
            base_image_uri=Constants.get_base_uri(),
            batch_mode=batch_mode
        )

        # 更新集合
        if manifest_info:
            print("更新报纸集合...")
            collection_slug = to_pinyin(collection_label)
            collection_path = Path(PathConfig.get_default_output_dir()) / PathConfig.IIIF_DIR_NAME / PathConfig.MANIFEST_DIR_NAME / collection_slug / PathConfig.COLLECTION_FILENAME
            self.collection_updater.update_newspaper_collection(
                collection_path=collection_path,
                collection_label=collection_label,
                manifest_info=manifest_info,
                base_uri=Constants.get_base_uri()
            )

            print("更新顶级集合...")
            self.collection_updater.update_top_level_collection(
                output_dir=Path(PathConfig.get_default_output_dir()),
                base_uri=Constants.get_base_uri(),
                collection_label=collection_label
            )

            print("自动发现并更新顶级集合...")
            self.collection_updater.update_top_level_collection(
                output_dir=Path(PathConfig.get_default_output_dir()),
                base_uri=Constants.get_base_uri(),
                auto_discover=True
            )

        print("完成!")
        print(f"输出文件位于: {PathConfig.get_default_output_dir()}")
        return True

    def batch_convert(
        self,
        folder: str,
        batch_mode: bool = True
    ) -> bool:
        """
        批量转换PDF文件

        Args:
            folder: 文件夹路径
            batch_mode: 是否为批处理模式

        Returns:
            是否成功
        """
        folder_path = Path(folder)
        if not folder_path.exists():
            print(f"错误: 文件夹 {folder} 不存在")
            return False

        pdf_files = list(folder_path.glob("*.pdf"))
        if not pdf_files:
            print(f"错误: 文件夹中没有找到PDF文件")
            return False

        print(f"找到 {len(pdf_files)} 个PDF文件")

        successful = 0
        failed = 0

        for pdf_file in pdf_files:
            print(f"\n处理: {pdf_file.name}")

            collection_label = pdf_file.parent.name
            issue_number = pdf_file.stem

            if self.convert(str(pdf_file), collection_label, issue_number, batch_mode):
                successful += 1
            else:
                failed += 1

        print(f"\n批处理完成!")
        print(f"成功: {successful} 个文件")
        print(f"失败: {failed} 个文件")

        return failed == 0


def main():
    """主函数，支持命令行参数"""
    if len(sys.argv) < 2:
        print("用法: python main.py <pdf文件路径> [报刊名称] [期次号] [--batch]")
        print("  --batch: 批处理模式，直接复制图片而不生成IIIF瓦片")
        sys.exit(1)

    adapter = CLIAdapter()

    pdf_file = sys.argv[1]
    collection_label = sys.argv[2] if len(sys.argv) > 2 else "默认报刊"
    issue_number = sys.argv[3] if len(sys.argv) > 3 else "001"
    batch_mode = "--batch" in sys.argv

    success = adapter.convert(pdf_file, collection_label, issue_number, batch_mode)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
