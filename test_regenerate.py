#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本：重新生成manifest.json文件
"""

import os
import sys
from pathlib import Path

# 设置开发环境
os.environ['IIIF_ENV'] = 'development'

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from main import generate_iiif, extract_images_from_pdf
from config import Constants

def test_regenerate():
    """测试重新生成manifest.json"""
    print(f"当前环境: {os.getenv('IIIF_ENV')}")
    print(f"Base URI: {Constants.get_base_uri()}")
    print(f"Base Image URI: {Constants.get_base_image_uri()}")
    
    # 查找PDF文件
    pdf_path = Path("data/newspaper/生活周刊")
    pdf_files = list(pdf_path.glob("*.pdf"))
    
    if not pdf_files:
        print("未找到PDF文件")
        return
    
    pdf_file = pdf_files[0]
    print(f"处理PDF文件: {pdf_file}")
    
    # 提取图像
    try:
        images = extract_images_from_pdf(str(pdf_file))
        print(f"提取到 {len(images)} 张图像")
        
        # 生成IIIF
        manifest_info = generate_iiif(
            images=images,
            pdf=str(pdf_file),
            collection_label="生活周刊",
            issue_number="第01卷第001期",
            metadata=[],
            manifest_label="生活周刊 - 第01卷第001期",
            manifest_summary="生活周刊数字化版本",
            base_uri=Constants.get_base_uri(),
            base_image_uri=Constants.get_base_image_uri(),
            output_path="output",
            tile_size=512
        )
        
        print(f"生成成功: {manifest_info}")
        
    except Exception as e:
        print(f"生成失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_regenerate()