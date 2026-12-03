# PDF转IIIF工具

<div align="center">

**将PDF文档转换为IIIF（国际图像互操作框架）格式的桌面工具**

[Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
[Pydantic](https://img.shields.io/badge/Pydantic-1.10+-green.svg)

</div>

## 📖 什么是IIIF？

IIIF（International Image Interoperability Framework）是国际图像互操作框架，用于数字化图像的高效交付、交换和使用。本工具可以将PDF文档转换为符合IIIF Presentation API v3标准的格式，便于在Web上展示和操作高分辨率图像。

## ✨ 功能特性

- 🖼️ **PDF图像提取** - 自动从PDF中提取高质量图像
- 🎨 **IIIF格式转换** - 生成符合IIIF v3标准的Manifest和Collection
- 🔧 **批量处理** - 支持批量转换多个PDF文件
- 📝 **元数据管理** - 自动生成和管理文档元数据
- 🏷️ **智能标签** - 根据文件名自动生成规范的标签
- 🖥️ **图形界面** - 简洁易用的桌面GUI界面
- 📊 **进度追踪** - 实时显示转换进度和日志

## 🚀 快速开始

### 1. 环境准备

确保您的系统已安装 Python 3.8 或更高版本：

```bash
python --version
# 输出应为 Python 3.8 或更高版本
```

### 2. 克隆项目

```bash
git clone https://github.com/Harryleft/pdf2iiif.git
cd pdf2iiif
```

### 3. 安装依赖

```bash
# 安装项目依赖
pip install -r requirements.txt
```

**重要提示**：本项目依赖 `iiif_prezi3`，需要 Pydantic v1.x 版本（与v2不兼容）。安装时会自动处理版本依赖。

### 4. 运行应用

#### 方式一：GUI模式（推荐）

```bash
python -m src.app
```

#### 方式二：命令行模式

```bash
python -m src.main --pdf your_document.pdf --output ./output --base-uri http://example.com/iiif/3
```

## 📖 使用指南

### GUI模式使用步骤

1. **启动应用**
   ```bash
   python -m src.app
   ```

2. **配置转换参数**
   - 选择PDF文件路径
   - 设置输出目录
   - 配置基础URI
   - 选择瓦片大小（256/512/1024）
   - 选择API版本（2或3）

3. **添加元数据（可选）**
   - 来源机构
   - 期号信息
   - 其他自定义元数据

4. **开始转换**
   - 点击"转换"按钮
   - 查看日志窗口了解进度
   - 等待转换完成

5. **查看结果**
   - 输出目录包含：
     - `iiif/manifests/` - IIIF清单文件
     - `iiif/images/` - 提取的图像文件
     - `collection.json` - 集合文件（如有）

### 命令行模式参数

```bash
python -m src.main [OPTIONS]

选项:
  --pdf PATH           PDF文件路径（必需）
  --output PATH        输出目录（必需）
  --base-uri URI       IIIF基础URI（必需）
  --image-uri URI      图像服务URI（可选）
  --tile-size INT      瓦片大小：256/512/1024（默认：512）
  --api-version STR    API版本：2/3（默认：3）
  --metadata JSON      元数据JSON文件（可选）
```

### 批量处理

1. 在GUI中切换到"批处理"模式
2. 选择包含多个PDF文件的目录
3. 配置统一的转换参数
4. 开始批量转换

## 📁 项目结构

```
pdf2iiif/
├── src/
│   ├── core/                    # 核心业务逻辑
│   │   ├── config/            # 配置管理
│   │   ├── pdf/               # PDF图像提取
│   │   ├── iiif/              # IIIF格式生成
│   │   ├── collection/        # 集合管理
│   │   ├── metadata/          # 元数据处理
│   │   ├── batch/             # 批处理
│   │   └── conversion/        # 转换编排
│   ├── infrastructure/         # 基础设施层
│   │   ├── logging/           # 日志系统
│   │   ├── persistence/        # 文件操作
│   │   └── i18n/              # 国际化
│   ├── interfaces/            # 接口定义
│   ├── adapters/              # 适配器层
│   │   ├── cli/               # 命令行入口
│   │   └── gui/               # GUI界面
│   └── shared/                # 共享工具
├── tests/                     # 测试文件
├── requirements.txt           # 依赖列表
└── README.md                  # 本文档
```

## 🔧 配置说明

### 环境变量

```bash
# 设置IIIF服务环境
export IIIF_ENV=production  # 或 development

# 设置默认基础URI（可选）
export IIIF_BASE_URI=http://example.com/iiif/3
```

### IIIF输出格式

转换后生成的文件结构：

```
output/
└── iiif/
    ├── manifests/
    │   ├── publication1/
    │   │   ├── collection.json
    │   │   └── manifest.json
    │   └── publication2/
    │       ├── collection.json
    │       └── manifest.json
    └── images/
        ├── publication1_page_0001.jpg
        ├── publication1_page_0002.jpg
        └── ...
```

### IIIF Manifest 示例

```json
{
  "@context": "http://iiif.io/api/presentation/3/context.json",
  "id": "http://example.com/iiif/3/manifest/publication1",
  "type": "Manifest",
  "label": {"zh": ["第一卷第一期"]},
  "summary": {"zh": ["韬奋纪念馆刊物数字化"]},
  "metadata": [
    {"label": {"zh": ["来源"]}, "value": {"zh": ["韬奋纪念馆"]}},
    {"label": {"zh": ["期号"]}, "value": {"zh": ["第1期"]}}
  ],
  "items": [
    {
      "id": "http://example.com/iiif/3/canvas/page1",
      "type": "Canvas",
      "label": {"zh": ["第1页"]},
      "height": 4000,
      "width": 3000,
      "thumbnail": [
        {
          "id": "http://example.com/iiif/3/image/page1/full/90,/0/default.jpg",
          "type": "ImageService3",
          "service": {
            "id": "http://example.com/iiif/3/image/page1",
            "type": "ImageService3",
            "protocol": "http://iiif.io/api/image/3"
          }
        }
      ]
    }
  ]
}
```

## 🧪 开发指南

### 运行测试

```bash
# 运行所有测试
pytest tests/

# 运行特定测试文件
pytest tests/test_standalone.py -v

# 查看测试覆盖率
pytest --cov=src tests/
```

### 代码结构说明

- **core/** - 核心业务逻辑，不依赖UI框架
- **infrastructure/** - 跨领域关注点（日志、文件、国际化）
- **interfaces/** - 定义抽象接口，解耦依赖
- **adapters/** - 连接外部系统（CLI、GUI）

### 添加新功能

1. 在 `src/core/` 中添加业务逻辑
2. 在 `src/interfaces/` 定义接口（如需要）
3. 在 `src/adapters/` 中实现UI或CLI集成
4. 在 `tests/` 添加对应测试

## 📚 依赖说明

| 依赖包 | 版本 | 用途 |
|--------|------|------|
| PyMuPDF | latest | PDF解析和图像提取 |
| iiif-prezi3 | ^1.0 | IIIF Presentation API v3 |
| Pillow | latest | 图像处理 |
| tkinter | 内置 | GUI界面 |
| pytest | latest | 测试框架 |

## ⚠️ 常见问题

### 1. Pydantic 版本兼容性

**问题**：`TypeError: To define root models, use pydantic.RootModel`

**解决**：确保使用 Pydantic v1.x
```bash
pip install "pydantic>=1.9.2,<2.0.0"
```

### 2. PDF文件无法打开

**问题**：PDF文件损坏或密码保护

**解决**：
- 确认PDF文件未加密
- 检查PDF文件完整性
- 尝试用PDF阅读器打开验证

### 3. 内存不足

**问题**：处理大型PDF时内存不足

**解决**：
- 减少并发任务数
- 分批处理PDF文件
- 增加系统可用内存

### 4. 中文编码问题

**问题**：生成的文件名或内容乱码

**解决**：
- 确保文件使用UTF-8编码保存
- 检查系统默认编码设置

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 开发规范

- 遵循 PEP 8 编码规范
- 添加单元测试覆盖新功能
- 更新相关文档
- 确保所有测试通过

## 📄 许可证

仓库保留了[上游项目](https://github.com/donaldgray/pdftomanifest)的 [LICENSE](LICENSE) 文件，正文为 MIT License，包含上游版权声明。

## 📞 联系方式

- [项目主页](https://github.com/Harryleft/pdf2iiif)
- [问题反馈](https://github.com/Harryleft/pdf2iiif/issues)

## 🙏 致谢

感谢以下开源项目的贡献：

- [iiif-prezi3](https://github.com/iiif-prezi/iiif-prezi3) - IIIF Presentation API Python库
- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) - PDF处理库
- [Pillow](https://github.com/python-pillow/Pillow) - 图像处理库

---

<div align="center">

**让数字化文化遗产更容易访问和共享**

Made with ❤️ by PDF2IIIF Team

</div>
