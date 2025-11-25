#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从鸟类图鉴EPUB文件中提取鸟类名称和图片
"""

import zipfile
import os
import re
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import io

def is_likely_bird_image(img_path, bird_name, img_element=None):
    """
    判断是否可能是鸟类图片
    
    Args:
        img_path: 图片路径
        bird_name: 提取的鸟类名称
        img_element: BeautifulSoup图片元素
    
    Returns:
        bool: 是否可能是鸟类图片
    """
    # 文件名和路径中的排除关键词(不区分大小写)
    exclude_keywords = [
        'cover', 'contents', 'title', 'logo', 'icon', 'banner',
        '封面', '目录', '标题', '图标', '版权', 'copyright',
        'toc', 'index', 'preface', '前言', '序言', '附录',
        'appendix', 'background', '背景', 'decoration', '装饰'
    ]
    
    # 检查图片路径和文件名
    img_path_lower = img_path.lower()
    img_basename = Path(img_path).stem.lower()
    
    for keyword in exclude_keywords:
        if keyword in img_path_lower or keyword in img_basename:
            return False
    
    # 鸟类名称的排除关键词
    name_exclude = [
        'contents', 'table of contents', 'index', 'preface',
        '目录', '索引', '前言', '序言', '版权', '封面',
        'copyright', 'title page', '标题页'
    ]
    
    bird_name_lower = bird_name.lower()
    for keyword in name_exclude:
        if keyword in bird_name_lower:
            return False
    
    # 如果名称太短或只是数字,可能不是有效的鸟名
    if len(bird_name.strip()) < 2:
        return False
    
    if bird_name.strip().isdigit():
        return False
    
    # 检查图片元素的class属性
    if img_element:
        img_class = ' '.join(img_element.get('class', [])).lower()
        for keyword in exclude_keywords:
            if keyword in img_class:
                return False
    
    return True

def extract_birds_from_epub(epub_path, output_dir='bird_images'):
    """
    从EPUB文件中提取鸟类名称和图片
    
    Args:
        epub_path: EPUB文件路径
        output_dir: 图片输出目录
    """
    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    print(f"正在处理文件: {epub_path}")
    print(f"输出目录: {output_path.absolute()}")
    
    # 提取的鸟类信息
    bird_info = []
    excluded_count = 0
    
    try:
        # 打开EPUB文件(本质是ZIP文件)
        with zipfile.ZipFile(epub_path, 'r') as epub:
            # 列出所有文件
            file_list = epub.namelist()
            
            # 找到所有HTML/XHTML文件
            html_files = [f for f in file_list if f.endswith(('.html', '.xhtml', '.htm'))]
            
            # 找到所有图片文件
            image_files = {f for f in file_list if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp'))}
            
            print(f"\n找到 {len(html_files)} 个HTML文件")
            print(f"找到 {len(image_files)} 个图片文件")
            
            # 解析HTML文件,提取鸟类名称和对应的图片
            for html_file in html_files:
                try:
                    content = epub.read(html_file).decode('utf-8', errors='ignore')
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    # 查找图片标签
                    images = soup.find_all('img')
                    
                    for img in images:
                        img_src = img.get('src', '')
                        if not img_src:
                            continue
                        
                        # 处理相对路径
                        img_path = img_src
                        if not img_path.startswith('/'):
                            # 相对路径,需要结合HTML文件的目录
                            html_dir = os.path.dirname(html_file)
                            img_path = os.path.normpath(os.path.join(html_dir, img_src)).replace('\\', '/')
                        else:
                            img_path = img_path.lstrip('/')
                        
                        # 检查图片是否在epub中
                        if img_path not in image_files:
                            # 尝试其他可能的路径
                            possible_paths = [
                                img_src.lstrip('/'),
                                img_src.lstrip('../'),
                                os.path.basename(img_src)
                            ]
                            for possible_path in possible_paths:
                                if possible_path in image_files:
                                    img_path = possible_path
                                    break
                        
                        if img_path not in image_files:
                            continue
                        
                        # 尝试找到鸟类名称
                        bird_name = None
                        
                        # 方法1: 查找图片的alt属性
                        if img.get('alt'):
                            bird_name = img.get('alt').strip()
                        
                        # 方法2: 查找图片附近的文本(标题、段落等)
                        if not bird_name:
                            # 查找父元素中的标题
                            parent = img.find_parent(['div', 'section', 'figure'])
                            if parent:
                                # 查找标题标签
                                heading = parent.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                                if heading:
                                    bird_name = heading.get_text().strip()
                                # 查找figcaption
                                elif parent.find('figcaption'):
                                    bird_name = parent.find('figcaption').get_text().strip()
                        
                        # 方法3: 查找图片前后的文本
                        if not bird_name:
                            # 查找图片前面的标题
                            prev_heading = img.find_previous(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                            if prev_heading:
                                bird_name = prev_heading.get_text().strip()
                        
                        # 方法4: 使用图片文件名
                        if not bird_name:
                            bird_name = Path(img_path).stem
                        
                        # 清理鸟类名称
                        bird_name = clean_bird_name(bird_name)
                        
                        # 过滤非鸟类图片
                        if bird_name and img_path:
                            if is_likely_bird_image(img_path, bird_name, img):
                                bird_info.append({
                                    'name': bird_name,
                                    'image_path': img_path,
                                    'html_file': html_file
                                })
                            else:
                                excluded_count += 1
                                print(f"  排除非鸟类图片: {bird_name} ({Path(img_path).name})")
                
                except Exception as e:
                    print(f"处理HTML文件 {html_file} 时出错: {e}")
                    continue
            
            # 去重(同一鸟名可能对应多张图片)
            print(f"\n找到 {len(bird_info)} 个有效的鸟类-图片对")
            print(f"已排除 {excluded_count} 个非鸟类图片")
            
            # 保存图片
            saved_count = 0
            for idx, info in enumerate(bird_info, 1):
                try:
                    img_data = epub.read(info['image_path'])
                    
                    # 获取图片扩展名
                    ext = Path(info['image_path']).suffix
                    if not ext:
                        ext = '.jpg'
                    
                    # 构建输出文件名
                    safe_name = sanitize_filename(info['name'])
                    output_file = output_path / f"{safe_name}{ext}"
                    
                    # 如果文件名已存在,添加序号
                    counter = 1
                    original_output_file = output_file
                    while output_file.exists():
                        output_file = output_path / f"{safe_name}_{counter}{ext}"
                        counter += 1
                    
                    # 保存图片
                    with open(output_file, 'wb') as f:
                        f.write(img_data)
                    
                    print(f"[{idx}/{len(bird_info)}] 已保存: {info['name']} -> {output_file.name}")
                    saved_count += 1
                
                except Exception as e:
                    print(f"保存图片 {info['name']} 时出错: {e}")
                    continue
            
            print(f"\n完成! 成功保存 {saved_count} 张图片到 {output_path.absolute()}")
    
    except Exception as e:
        print(f"处理EPUB文件时出错: {e}")
        raise

def clean_bird_name(name):
    """清理鸟类名称"""
    if not name:
        return "未知鸟类"
    
    # 移除多余的空白
    name = ' '.join(name.split())
    
    # 移除常见的前缀后缀
    patterns_to_remove = [
        r'^图\s*\d+[\s:：.-]*',
        r'^Fig\.?\s*\d+[\s:：.-]*',
        r'^Figure\s*\d+[\s:：.-]*',
        r'^\d+[\s.、:：-]+',
    ]
    
    for pattern in patterns_to_remove:
        name = re.sub(pattern, '', name, flags=re.IGNORECASE)
    
    name = name.strip(' :：.-')
    
    return name if name else "未知鸟类"

def sanitize_filename(filename):
    """清理文件名,移除非法字符"""
    # Windows非法字符
    illegal_chars = r'[<>:"/\\|?*]'
    filename = re.sub(illegal_chars, '_', filename)
    
    # 移除控制字符
    filename = re.sub(r'[\x00-\x1f\x7f]', '', filename)
    
    # 限制长度
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename.strip()

def main():
    """主函数"""
    epub_file = "Birds.epub"
    output_dir = "bird_images"
    
    if not os.path.exists(epub_file):
        print(f"错误: 找不到文件 {epub_file}")
        return
    
    extract_birds_from_epub(epub_file, output_dir)

if __name__ == "__main__":
    main()
