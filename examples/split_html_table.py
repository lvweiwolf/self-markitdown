"""
读取 Markdown 文件中的 HTML 表格，按指定行数拆分，每个分段包含表头。
拆分后的表格写入同一个 Markdown 文件，使用分隔符分隔。
"""

import re
import os
from pathlib import Path


def extract_html_tables(markdown_content: str) -> list[str]:
    """从 Markdown 内容中提取所有 HTML 表格"""
    # 匹配 <table>...</table> 标签（支持多行）
    table_pattern = re.compile(r'<table[^>]*>.*?</table>', re.DOTALL | re.IGNORECASE)
    return table_pattern.findall(markdown_content)


def parse_table_structure(table_html: str) -> tuple[list[str], list[str]]:
    """
    解析 HTML 表格结构，返回表头行和数据行
    
    Returns:
        tuple: (表头行列表, 数据行列表)
    """
    # 提取 thead 部分
    thead_match = re.search(r'<thead[^>]*>(.*?)</thead>', table_html, re.DOTALL | re.IGNORECASE)
    
    # 提取 tbody 部分
    tbody_match = re.search(r'<tbody[^>]*>(.*?)</tbody>', table_html, re.DOTALL | re.IGNORECASE)
    
    # 提取所有 tr 行
    tr_pattern = re.compile(r'<tr[^>]*>(.*?)</tr>', re.DOTALL | re.IGNORECASE)
    
    header_rows = []
    data_rows = []
    
    if thead_match:
        # 从 thead 提取表头行
        thead_content = thead_match.group(1)
        header_rows = tr_pattern.findall(thead_content)
    
    if tbody_match:
        # 从 tbody 提取数据行
        tbody_content = tbody_match.group(1)
        data_rows = tr_pattern.findall(tbody_content)
    
    # 如果没有 thead/tbody 结构，尝试直接从表格提取
    if not header_rows and not data_rows:
        all_rows = tr_pattern.findall(table_html)
        if all_rows:
            # 假设第一行是表头
            header_rows = [all_rows[0]]
            data_rows = all_rows[1:]
    
    return header_rows, data_rows


def compress_html(html: str) -> str:
    """
    压缩 HTML 内容，移除所有多余空白和换行
    """
    # 移除换行符和多余空白
    html = re.sub(r'\s+', ' ', html)
    # 移除标签之间的空白
    html = re.sub(r'>\s+<', '><', html)
    # 移除首尾空白
    return html.strip()


def rebuild_table(header_rows: list[str], data_rows: list[str], table_attrs: str = "") -> str:
    """
    根据表头行和数据行重建 HTML 表格（压缩格式，单行输出）
    """
    thead_content = "".join(f"<tr>{compress_html(row)}</tr>" for row in header_rows)
    tbody_content = "".join(f"<tr>{compress_html(row)}</tr>" for row in data_rows)
    
    # 压缩格式：所有内容在一行
    return f"<table{table_attrs}><thead>{thead_content}</thead><tbody>{tbody_content}</tbody></table>"


def get_table_attributes(table_html: str) -> str:
    """提取 table 标签的属性"""
    match = re.match(r'<table([^>]*)>', table_html, re.IGNORECASE)
    if match:
        attrs = match.group(1).strip()
        return f" {attrs}" if attrs else ""
    return ""


def split_html_table(table_html: str, rows_per_chunk: int = 20) -> list[str]:
    """
    将 HTML 表格按指定行数拆分，每个分段包含表头
    
    Args:
        table_html: HTML 表格字符串
        rows_per_chunk: 每个分段的行数（默认 20）
    
    Returns:
        list: 拆分后的表格列表
    """
    header_rows, data_rows = parse_table_structure(table_html)
    table_attrs = get_table_attributes(table_html)
    
    if not data_rows:
        # 没有数据行，返回原表格
        return [table_html]
    
    chunks = []
    for i in range(0, len(data_rows), rows_per_chunk):
        chunk_data = data_rows[i:i + rows_per_chunk]
        chunk_table = rebuild_table(header_rows, chunk_data, table_attrs)
        chunks.append(chunk_table)
    
    return chunks


def process_markdown_file(
    input_path: str,
    output_path: str = None,
    rows_per_chunk: int = 20,
    separator: str = "\n\n---分隔符---\n\n"
) -> str:
    """
    处理 Markdown 文件，拆分其中的 HTML 表格，
    将所有拆分后的表格写入同一个文件，使用分隔符分隔
    
    Args:
        input_path: 输入 Markdown 文件路径
        output_path: 输出文件路径（默认在原文件名后加 _split）
        rows_per_chunk: 每个分段的行数
        separator: 分隔符
    
    Returns:
        str: 生成的输出文件路径
    """
    input_path = Path(input_path)
    
    if output_path is None:
        output_path = input_path.parent / f"{input_path.stem}_split{input_path.suffix}"
    else:
        output_path = Path(output_path)
    
    # 读取文件内容
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取表格
    tables = extract_html_tables(content)
    
    if not tables:
        print(f"未在文件中找到 HTML 表格: {input_path}")
        return None
    
    all_chunks = []
    total_chunks = 0
    
    for table_idx, table in enumerate(tables):
        chunks = split_html_table(table, rows_per_chunk)
        
        for chunk_idx, chunk in enumerate(chunks):
            header_rows, data_rows = parse_table_structure(chunk)
            row_count = len(data_rows)
            print(f"表格 {table_idx + 1} 分段 {chunk_idx + 1}: {row_count} 行数据")
            all_chunks.append(chunk)
            total_chunks += 1
    
    # 将所有分段用分隔符连接
    output_content = separator.join(all_chunks)
    
    # 写入文件
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(output_content)
    
    print(f"\n输出文件: {output_path}")
    print(f"共拆分 {len(tables)} 个表格，生成 {total_chunks} 个分段")
    
    return str(output_path)


def process_markdown_content(
    markdown_content: str,
    rows_per_chunk: int = 20,
    separator: str = "\n\n---分隔符---\n\n"
) -> str:
    """
    处理 Markdown 内容字符串，拆分其中的 HTML 表格
    
    Args:
        markdown_content: Markdown 内容
        rows_per_chunk: 每个分段的行数
        separator: 分隔符
    
    Returns:
        str: 拆分后的内容（用分隔符连接）
    """
    tables = extract_html_tables(markdown_content)
    
    if not tables:
        return markdown_content
    
    all_chunks = []
    for table in tables:
        chunks = split_html_table(table, rows_per_chunk)
        all_chunks.extend(chunks)
    
    return separator.join(all_chunks)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='拆分 Markdown 文件中的 HTML 表格')
    parser.add_argument('input', help='输入 Markdown 文件路径')
    parser.add_argument('-o', '--output', help='输出文件路径（默认在原文件名后加 _split）')
    parser.add_argument('-r', '--rows', type=int, default=20, help='每个分段的行数（默认 20）')
    
    args = parser.parse_args()
    
    output_file = process_markdown_file(
        input_path=args.input,
        output_path=args.output,
        rows_per_chunk=args.rows
    )