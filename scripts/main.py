#!/usr/bin/env python3
"""
微信公众号文章生成器 - 主入口
根据主题生成专业公众号文章，支持 Gemini 出图或段落配图建议，保存到本地并可发布到草稿箱
"""

import os
import re
import sys
import argparse
from pathlib import Path
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from generate_article import ArticleGenerator
from generate_cover import CoverGenerator
from publish_draft import WeChatDraftPublisher


def extract_sections(content: str) -> list:
    """从文章内容中提取正文段落（支持 1. 或 1\\. 格式）"""
    import re
    sections = []
    lines = content.split('\n')
    current_section = None
    
    for line in lines:
        line_stripped = line.strip()
        
        # 识别编号段落 (1. 或 1\. 开头的行)
        # 匹配: "1." 单独一行，或 "1. 标题内容"
        match = re.match(r'^(\d+)\\?\.(\s+(.*))?$', line_stripped)
        
        if match:
            if current_section and current_section.get('content'):
                sections.append(current_section)
            
            section_num = match.group(1)
            title = match.group(3).strip() if match.group(3) else f"段落{section_num}"
            
            current_section = {
                'title': f"{section_num}. {title}",
                'content': ''
            }
        elif current_section is not None:
            current_section['content'] += line + ' '
    
    if current_section and current_section.get('content'):
        sections.append(current_section)
    
    return sections


def normalize_section_title(title: str) -> str:
    """标准化段落标题，兼容 1. / 1\\. / ## 1. 格式"""
    title = title.strip()
    title = title.lstrip('#').strip()
    match = re.match(r'^(\d+)\\?\.\s*(.*)$', title)
    if not match:
        return title
    section_num = match.group(1)
    section_rest = match.group(2).strip()
    return f"{section_num}. {section_rest}".strip() if section_rest else f"{section_num}."


def extract_section_key_from_line(line: str) -> str:
    """从单行中提取段落键，非段落行返回空字符串"""
    line = line.strip()
    if not line:
        return ""
    return normalize_section_title(line) if re.match(r'^(#{1,6}\s*)?\d+\\?\.\s*.*$', line) else ""


def inject_section_assets(
    content: str,
    section_images: dict,
    section_suggestions: dict,
    articles_dir: Path
) -> str:
    """在编号段落后插入图片或配图建议"""
    lines = content.split('\n')
    new_lines = []
    
    for line in lines:
        new_lines.append(line)
        section_key = extract_section_key_from_line(line)
        if not section_key:
            continue
        
        image_path = section_images.get(section_key)
        suggestion = section_suggestions.get(section_key)
        if not image_path and not suggestion:
            continue
        
        new_lines.append('')
        if image_path:
            try:
                rel_path = os.path.relpath(image_path, articles_dir)
            except ValueError:
                rel_path = image_path
            new_lines.append(f'![{section_key}]({rel_path})')
            new_lines.append('')
        
        if suggestion:
            new_lines.append(f'> 配图建议：{suggestion}')
            new_lines.append('')
    
    return '\n'.join(new_lines)


def main():
    parser = argparse.ArgumentParser(description='微信公众号文章生成器')
    parser.add_argument('--topic', '-t', required=True, help='文章主题')
    parser.add_argument('--style', '-s', default='sikai_style', help='风格模板 (默认: sikai_style)')
    parser.add_argument('--theme', default='斯凯', 
                        choices=['斯凯'],
                        help='排版主题 (默认: 斯凯)')
    parser.add_argument('--publish', '-p', action='store_true', help='发布到微信草稿箱')
    parser.add_argument(
        '--image-mode',
        default='gemini',
        choices=['gemini', 'suggestion'],
        help='配图模式: gemini=调用Gemini生成图片; suggestion=仅生成配图建议'
    )
    parser.add_argument('--max-images', type=int, default=3, help='最多处理段落数 (默认: 3)')
    parser.add_argument('--no-images', action='store_true', help='不生成配图（兼容旧参数）')
    parser.add_argument('--no-search', action='store_true', help='不联网搜索')
    parser.add_argument('--output', '-o', help='输出目录')
    
    args = parser.parse_args()
    image_mode = 'none' if args.no_images else args.image_mode
    do_search = not args.no_search
    
    # 设置输出目录
    output_dir = Path(args.output) if args.output else Path(__file__).parent.parent / 'output'
    articles_dir = output_dir / 'articles'
    images_dir = output_dir / 'images'
    articles_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)
    
    print("="*60)
    print("📝 微信公众号文章生成器")
    print("="*60)
    print(f"主题: {args.topic}")
    print(f"风格: {args.style}")
    print(f"排版主题: {args.theme}")
    print(f"发布: {'是' if args.publish else '否'}")
    print(f"配图模式: {image_mode}")
    print(f"联网搜索: {'是' if do_search else '否'}")
    print("="*60)
    
    # Step 1: 生成文章（含联网搜索）
    print("\n🚀 Step 1: 生成文章")
    article_gen = ArticleGenerator()
    try:
        article = article_gen.generate(topic=args.topic, style=args.style, search=do_search)
    except Exception as e:
        print(f"❌ 文章生成失败: {e}")
        print("   请检查 .env 中的 OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL")
        print("   或改为配置 GEMINI_API_KEY，脚本会自动回退到 Gemini")
        return 1

    if not article:
        print("❌ 文章生成失败")
        return 1
    
    # 生成文章ID
    article_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    article_image_dir = images_dir / article_id
    article_image_dir.mkdir(parents=True, exist_ok=True)
    
    cover_path = None
    illustration_paths = []
    section_images = {}
    section_suggestions = {}
    
    sections = extract_sections(article['content'])
    max_sections = min(len(sections), max(0, args.max_images))
    print(f"   检测到 {len(sections)} 个编号段落，计划处理 {max_sections} 个")
    
    if image_mode == 'gemini' and max_sections > 0:
        # Step 2: Gemini 生成配图
        print("\n🚀 Step 2: Gemini 生成配图")
        cover_gen = CoverGenerator(output_dir=str(article_image_dir))
        
        for i, section in enumerate(sections[:max_sections]):
            ai_img = cover_gen.generate_illustration(
                section_title=section['title'],
                section_content=section['content'],
                index=i
            )
            if ai_img:
                illustration_paths.append(ai_img)
                section_images[normalize_section_title(section['title'])] = ai_img
        
        # Step 3: 生成封面图
        print("\n🚀 Step 3: 生成封面图")
        cover_path = cover_gen.generate(
            title=article['title'],
            summary=article['summary']
        )
    elif image_mode == 'suggestion' and max_sections > 0:
        # Step 2: AI 生成配图建议
        print("\n🚀 Step 2: 生成配图建议")
        for section in sections[:max_sections]:
            suggestion = article_gen.suggest_image_for_section(
                section_title=section['title'],
                section_content=section['content']
            )
            if suggestion:
                section_suggestions[normalize_section_title(section['title'])] = suggestion
    
    if image_mode == 'none':
        print("\nℹ️ 已跳过配图处理（--no-images）")
    
    # Step 4: 保存到本地（将图片嵌入到文章中）
    print("\n🚀 Step 4: 保存到本地")
    # 只用时间戳作为文件名，避免中文字符问题
    article_filename = f"{article_id}.md"
    article_path = articles_dir / article_filename
    
    content = inject_section_assets(
        content=article['content'],
        section_images=section_images,
        section_suggestions=section_suggestions,
        articles_dir=articles_dir
    )
    
    # 写入文章内容
    with open(article_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"   ✅ 文章已保存: {article_path}")
    if cover_path:
        print(f"   ✅ 封面图: {cover_path}")
    if illustration_paths:
        print(f"   ✅ 配图: {len(illustration_paths)} 张（已嵌入文章）")
    if section_suggestions:
        print(f"   ✅ 配图建议: {len(section_suggestions)} 条（已写入文章）")
    
    # Step 5: 发布到微信草稿箱（可选）
    if args.publish:
        print("\n🚀 Step 5: 发布到微信草稿箱")
        publisher = WeChatDraftPublisher()
        result = publisher.publish_draft(
            title=article['title'],
            content=content,
            cover_image=cover_path,
            images=illustration_paths,
            theme=args.theme
        )
        
        if result['success']:
            print(f"   ✅ {result['message']}")
        else:
            print(f"   ❌ 发布失败: {result['error']}")
    
    # 完成
    print("\n" + "="*60)
    print("✨ 完成！")
    print("="*60)
    print(f"📄 文章标题: {article['title']}")
    print(f"📊 文章字数: {article['word_count']}")
    print(f"📁 保存位置: {article_path}")
    if cover_path:
        print(f"🎨 封面图片: {cover_path}")
    if section_suggestions:
        print(f"💡 配图建议: {len(section_suggestions)} 条")
    print("="*60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
