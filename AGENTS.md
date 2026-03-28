# MarkItDown 项目上下文

## 项目概述

MarkItDown 是一个 Python 包和命令行工具，用于将各种文件格式转换为 Markdown 文本。主要用于 LLM 文本分析、索引等场景。

- **版本**: 0.1.6b2
- **Python 版本**: >=3.10 (支持 3.10, 3.11, 3.12, 3.13)
- **许可证**: MIT
- **原作者**: Adam Fourney (Microsoft)

## 架构设计

### 核心组件

| 组件 | 文件 | 描述 |
|------|------|------|
| `MarkItDown` | `_markitdown.py` | 主类，管理转换器注册和转换流程 |
| `DocumentConverter` | `_base_converter.py` | 抽象基类，所有转换器继承此类 |
| `DocumentConverterResult` | `_base_converter.py` | 转换结果，包含 markdown 文本和可选标题 |
| `StreamInfo` | `_stream_info.py` | 流元数据（mimetype, extension, charset, url 等） |

### 转换器优先级

```python
PRIORITY_SPECIFIC_FILE_FORMAT = 0.0   # 特定格式转换器（如 .docx, .pdf）
PRIORITY_GENERIC_FILE_FORMAT = 10.0   # 通用格式转换器（如 text/*）
```

优先级数值越小，越先尝试。同优先级按注册顺序（后注册先尝试）。

### 插件系统

通过 Python entry_points 实现：

```python
# setup.py 或 pyproject.toml
[project.entry-points."markitdown.plugin"]
my_plugin = "my_package.plugin:MyPlugin"
```

## 支持的文件格式

| 格式 | 转换器 | 可选依赖 |
|------|--------|----------|
| PDF | `PdfConverter` | `pdfminer.six`, `pdfplumber` |
| DOCX | `DocxConverter` | `mammoth`, `lxml` |
| XLSX | `XlsxConverter` | `pandas`, `openpyxl` |
| XLS | `XlsConverter` | `pandas`, `xlrd` |
| PPTX | `PptxConverter` | `python-pptx` |
| HTML | `HtmlConverter` | 内置 |
| RSS | `RssConverter` | 内置 |
| Wikipedia | `WikipediaConverter` | 内置 |
| YouTube | `YouTubeConverter` | `youtube-transcript-api` |
| Jupyter Notebook | `IpynbConverter` | 内置 |
| 图片 | `ImageConverter` | 内置 |
| 音频 | `AudioConverter` | `pydub`, `SpeechRecognition` |
| Outlook MSG | `OutlookMsgConverter` | `olefile` |
| EPUB | `EpubConverter` | 内置 |
| CSV | `CsvConverter` | 内置 |
| ZIP | `ZipConverter` | 内置（递归处理） |

Azure Document Intelligence 可作为替代 OCR 方案。

## 构建与运行

### 安装

```bash
# 从 PyPI 安装（基础版本）
pip install markitdown

# 安装所有可选依赖
pip install markitdown[all]

# 从源码安装
pip install -e .[all]
```

### 命令行使用

```bash
# 基本用法
markitdown path-to-file.pdf

# 从 stdin 读取
cat file.pdf | markitdown

# 指定输出文件
markitdown input.pdf -o output.md

# 提供文件类型提示
markitdown -x .pdf < input.bin

# 使用 Document Intelligence
markitdown -d -e https://your-endpoint.cognitiveservices.azure.com/ file.pdf

# 启用插件
markitdown -p file.pdf
```

### Python API

```python
from markitdown import MarkItDown

md = MarkItDown()
result = md.convert("test.xlsx")
print(result.markdown)  # 或 result.text_content (已弃用)

# 自定义配置
md = MarkItDown(
    enable_plugins=True,
    docintel_endpoint="https://your-endpoint.cognitiveservices.azure.com/"
)
```

### 开发命令

```bash
# 类型检查
mypy --install-types --non-interactive --ignore-missing-imports src/markitdown

# 运行测试
hatch run test

# 构建包
hatch build
```

## 自定义转换器

### 创建转换器

```python
from markitdown import DocumentConverter, DocumentConverterResult, StreamInfo
from typing import BinaryIO, Any

class MyConverter(DocumentConverter):
    def accepts(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any
    ) -> bool:
        # 快速判断是否能处理该文件
        return stream_info.extension == ".myext"

    def convert(
        self,
        file_stream: BinaryIO,
        stream_info: StreamInfo,
        **kwargs: Any
    ) -> DocumentConverterResult:
        # 执行转换
        content = file_stream.read().decode('utf-8')
        markdown = f"# Converted\n\n{content}"
        return DocumentConverterResult(markdown=markdown)
```

### 注册转换器

```python
from markitdown import MarkItDown, PRIORITY_SPECIFIC_FILE_FORMAT

md = MarkItDown(enable_builtins=False)
md.register_converter(MyConverter(), priority=PRIORITY_SPECIFIC_FILE_FORMAT)
```

### 替换内置转换器

参考 `examples/export_html_table.py` 示例，继承并重写转换器，然后通过 `ConverterRegistration` 替换。

## 目录结构

```
src/markitdown/
├── __init__.py          # 公开 API 导出
├── __main__.py          # CLI 入口
├── __about__.py         # 版本信息
├── _markitdown.py       # MarkItDown 主类
├── _base_converter.py   # 转换器基类
├── _stream_info.py      # 流信息数据类
├── _exceptions.py       # 异常定义
├── _uri_utils.py        # URI 处理工具
├── converters/          # 内置转换器
│   ├── _pdf_converter.py
│   ├── _docx_converter.py
│   ├── _xlsx_converter.py
│   └── ... (20+ 转换器)
└── converter_utils/     # 转换器辅助工具
    └── docx/            # DOCX 相关处理
        └── math/        # 数学公式转换 (OMML -> LaTeX)

examples/                # 示例代码
pyproject.toml           # 项目配置 (hatchling)
```

## 异常处理

| 异常 | 场景 |
|------|------|
| `MarkItDownException` | 基础异常类 |
| `UnsupportedFormatException` | 无匹配转换器 |
| `FileConversionException` | 转换过程失败 |
| `MissingDependencyException` | 缺少可选依赖 |

## 关键依赖

### 核心依赖（必须）
- `beautifulsoup4` - HTML 解析
- `requests` - HTTP 请求
- `markdownify` - HTML 转 Markdown
- `magika` - 文件类型检测
- `charset-normalizer` - 字符编码检测
- `defusedxml` - 安全 XML 解析

### 构建工具
- `hatchling` - 构建后端
- `mypy` - 类型检查
