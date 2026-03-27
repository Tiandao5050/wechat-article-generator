#!/usr/bin/env python3
"""
图片获取模块
使用 media-downloader skill 的 ImageDownloader 下载免费素材图片
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# 添加 media-downloader 路径
SKILLS_DIR = Path(__file__).parent.parent.parent
MEDIA_DOWNLOADER_DIR = SKILLS_DIR / 'media-downloader'
sys.path.insert(0, str(MEDIA_DOWNLOADER_DIR))


class ImageFetcher:
    """
    图片获取器
    
    使用 media-downloader skill 的 ImageDownloader 类
    支持 Pexels, Unsplash, Pixabay 免费素材
    """
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir) if output_dir else Path(__file__).parent.parent / 'output' / 'images'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 尝试导入 media-downloader 的 ImageDownloader
        self.downloader = None
        try:
            from media_cli import ImageDownloader
            self.downloader = ImageDownloader()
            print("✅ 已加载 media-downloader (Pexels/Unsplash/Pixabay)")
        except ImportError as e:
            print(f"⚠️ media-downloader 导入失败: {e}")
    
    def fetch_for_section(self, section_title: str, section_content: str, index: int) -> str:
        """
        为文章段落获取配图
        
        Args:
            section_title: 段落标题
            section_content: 段落内容
            index: 段落序号
            
        Returns:
            str: 图片保存路径，失败返回 None
        """
        print(f"\n📷 获取配图 #{index+1}: {section_title}")
        
        if not self.downloader:
            print("   ❌ 图片下载器不可用")
            return None
        
        # 提取搜索关键词
        keywords = self._extract_keywords(section_title, section_content)
        print(f"   🔍 搜索关键词: {keywords}")
        
        # 搜索图片
        results = self.downloader.search_all(keywords, count=3)
        
        if not results:
            print(f"   ⚠️ 未找到图片，尝试用英文搜索...")
            # 尝试用更简单的英文关键词
            english_keywords = self._translate_to_english(keywords)
            results = self.downloader.search_all(english_keywords, count=3)
        
        if not results:
            print(f"   ❌ 搜索无结果")
            return None
        
        # 下载第一张图片
        img = results[0]
        img_url = img.get('url') or img.get('original')
        
        if not img_url:
            print(f"   ❌ 无效图片URL")
            return None
        
        # 确定文件扩展名
        ext = img_url.split('.')[-1].split('?')[0][:4]
        if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
            ext = 'jpg'
        
        filename = f"illustration_{index+1}.{ext}"
        output_path = self.output_dir / filename
        
        # 下载图片
        result_path = self.downloader.download(img_url, filename, str(self.output_dir))
        
        if result_path and Path(result_path).exists():
            print(f"   ✅ 下载成功: {result_path}")
            return result_path
        else:
            print(f"   ❌ 下载失败")
            return None
    
    def _extract_keywords(self, title: str, content: str) -> str:
        """从标题和内容提取搜索关键词"""
        import re
        
        text = f"{title} {content[:200]}"
        
        # 检测书籍
        books = re.findall(r'《(.+?)》', text)
        if books:
            return f"{books[0]}"
        
        # 检测专有名词（大写英文）
        products = re.findall(r'\b[A-Z][a-zA-Z0-9]+\b', text)
        if products and len(products[0]) > 2:
            return products[0]
        
        # 使用标题中的核心词
        if title and len(title) > 3:
            # 去掉常见的无意义词
            stop_words = ['如何', '为什么', '怎么', '什么是', '关于', '的', '与', '和']
            clean_title = title
            for word in stop_words:
                clean_title = clean_title.replace(word, '')
            return clean_title.strip() if clean_title.strip() else title
        
        return "productivity learning"
    
    def _translate_to_english(self, chinese: str) -> str:
        """简单的中英文关键词映射"""
        mapping = {
            '学习': 'learning',
            '大脑': 'brain',
            '思考': 'thinking',
            '专注': 'focus',
            'AI': 'artificial intelligence',
            '人工智能': 'artificial intelligence',
            '工作': 'work',
            '效率': 'productivity',
            '记忆': 'memory',
            '阅读': 'reading',
            '写作': 'writing',
            '创意': 'creativity',
            '成长': 'growth',
            '能力': 'ability skill',
        }
        
        result = chinese
        for cn, en in mapping.items():
            if cn in chinese:
                result = en
                break
        
        return result if result != chinese else 'productivity'


# 测试代码
if __name__ == "__main__":
    fetcher = ImageFetcher()
    
    result = fetcher.fetch_for_section(
        section_title="保持深度学习的能力",
        section_content="在AI时代，我们需要保持深度学习的能力...",
        index=0
    )
    
    print(f"\n结果: {result}")
