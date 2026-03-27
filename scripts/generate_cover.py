#!/usr/bin/env python3
"""
封面图生成模块
使用 Gemini Imagen 生成符合公众号比例的封面图
"""

import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# 尝试导入 google.genai
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


class CoverGenerator:
    """封面图生成器"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir) if output_dir else Path(__file__).parent.parent / 'output' / 'images'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.api_key = os.getenv('GEMINI_API_KEY')
        self.client = None
        
        if GENAI_AVAILABLE and self.api_key:
            self.client = genai.Client(api_key=self.api_key)
    
    def generate(self, title: str, summary: str = "") -> str:
        """
        生成公众号封面图
        
        Args:
            title: 文章标题
            summary: 文章摘要
            
        Returns:
            str: 封面图保存路径
        """
        if not self.client:
            print("⚠️ Gemini API 未配置，无法生成封面图")
            return None
        
        print(f"🎨 生成封面图...")
        print(f"   标题: {title}")
        
        # 构建封面图提示词
        prompt = f"""
Create a professional WeChat article cover image:

Title: {title}
Summary: {summary[:100] if summary else 'A professional article about personal growth and productivity'}

Design requirements:
- Aspect ratio: 2.35:1 (horizontal, wide format for WeChat cover)
- Style: Modern, clean, professional
- Color scheme: Harmonious gradient colors
- Visual elements: Abstract or minimalist graphics related to the topic
- Typography: Include the Chinese title "{title[:20]}..." in a bold, readable font
- Mood: Inspiring, intellectual, warm
- NO realistic human faces
- NO complex detailed illustrations
- Focus on clean geometric shapes and smooth gradients
"""
        
        try:
            response = self.client.models.generate_images(
                model='imagen-3.0-generate-002',
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="16:9",  # 最接近 2.35:1 的可用比例
                    safety_filter_level="BLOCK_MEDIUM_AND_ABOVE",
                )
            )
            
            if response.generated_images:
                # 保存图片
                cover_path = self.output_dir / "cover.png"
                image_data = response.generated_images[0].image.image_bytes
                
                with open(cover_path, 'wb') as f:
                    f.write(image_data)
                
                print(f"✅ 封面图生成成功: {cover_path}")
                return str(cover_path)
            else:
                print("❌ 封面图生成失败：无返回结果")
                return None
                
        except Exception as e:
            print(f"❌ 封面图生成失败: {e}")
            return None
    
    def generate_illustration(self, section_title: str, section_content: str, index: int) -> str:
        """
        生成文章插图（AI 生成备选方案）
        
        Args:
            section_title: 段落标题
            section_content: 段落内容
            index: 段落序号
            
        Returns:
            str: 插图保存路径
        """
        if not self.client:
            return None
        
        print(f"🤖 AI 生成插图 #{index+1}...")
        
        prompt = f"""
Create an illustration for a WeChat article section:

Section title: {section_title}
Content preview: {section_content[:150]}

Design requirements:
- Aspect ratio: 16:9 (horizontal)
- Style: Modern flat illustration or abstract concept art
- Color scheme: Soft, harmonious colors
- Visual elements: Conceptual representation of the topic
- NO text included
- NO realistic human faces
- Clean and minimalist design
"""
        
        try:
            response = self.client.models.generate_images(
                model='imagen-3.0-generate-002',
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="16:9",
                    safety_filter_level="BLOCK_MEDIUM_AND_ABOVE",
                )
            )
            
            if response.generated_images:
                illustration_path = self.output_dir / f"illustration_{index+1}.png"
                image_data = response.generated_images[0].image.image_bytes
                
                with open(illustration_path, 'wb') as f:
                    f.write(image_data)
                
                print(f"   ✅ 生成成功: {illustration_path}")
                return str(illustration_path)
                
        except Exception as e:
            print(f"   ❌ 生成失败: {e}")
        
        return None


# 测试代码
if __name__ == "__main__":
    generator = CoverGenerator()
    
    cover = generator.generate(
        title="如何在AI时代保持深度学习能力",
        summary="探讨在人工智能快速发展的时代，如何保持独立思考和深度学习的能力"
    )
    
    print(f"\n封面图: {cover}")
