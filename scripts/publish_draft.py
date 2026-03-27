#!/usr/bin/env python3
"""
微信草稿箱发布模块
使用 Cookie/Token 方式发布到个人公众号草稿箱
支持 skill 本地配置、环境变量或 wechat-article-crawler 配置
"""

import os
import json
import requests
import markdown
from pathlib import Path
from datetime import datetime


class WeChatDraftPublisher:
    """微信草稿箱发布器（Cookie/Token 方式）"""
    
    def __init__(self):
        self.config = self._load_config()
        self.session = requests.Session()
        
        if self.config:
            print(f"✅ 已加载微信配置 (Token: {self.config.get('token', 'N/A')[:6]}...)")
        else:
            print("⚠️ 未找到微信配置，请配置 wechat_config.json 或 WECHAT_COOKIE/WECHAT_TOKEN")
    
    def _load_config(self) -> dict:
        """加载微信发布配置"""
        env_cookie = os.getenv('WECHAT_COOKIE', '').strip()
        env_token = os.getenv('WECHAT_TOKEN', '').strip()
        if env_cookie and env_token:
            return {
                'cookie': env_cookie,
                'token': env_token,
            }

        config_paths = [
            Path(__file__).parent.parent / 'wechat_config.json',
            Path(__file__).parent.parent.parent / 'wechat-article-crawler' / 'config.json',
            Path.home() / '.wechat-crawler' / 'config.json',
        ]
        
        for path in config_paths:
            if path.exists():
                try:
                    return json.loads(path.read_text(encoding='utf-8'))
                except Exception as e:
                    print(f"⚠️ 配置文件读取失败: {e}")
        
        return None
    
    def publish_draft(self, title: str, content: str, cover_image: str = None, 
                      images: list = None, theme: str = "橙心") -> dict:
        """
        发布文章到微信公众号草稿箱
        
        Args:
            title: 文章标题
            content: 文章内容（Markdown 格式）
            cover_image: 封面图路径
            images: 插图路径列表
            
        Returns:
            dict: 发布结果
        """
        if not self.config:
            return {
                'success': False,
                'error': '未配置微信凭证，请先配置 wechat_config.json 或环境变量 WECHAT_COOKIE/WECHAT_TOKEN'
            }
        
        cookie = self.config.get('cookie', '')
        token = self.config.get('token', '')
        
        if not cookie or not token:
            return {
                'success': False,
                'error': 'Cookie 或 Token 为空'
            }
        
        try:
            print("📤 正在发布到微信草稿箱...")
            
            # Step 1: 上传封面图
            cover_media_id = None
            if cover_image and Path(cover_image).exists():
                print("   上传封面图...")
                cover_media_id = self._upload_image(cover_image, cookie, token)
            
            # Step 2: 上传插图并收集微信图片URL
            image_urls = []  # 按顺序存储上传成功的图片URL
            if images:
                print(f"   上传 {len(images)} 张插图...")
                for i, img_path in enumerate(images):
                    if Path(img_path).exists():
                        wx_url = self._upload_image_for_content(img_path, cookie, token)
                        if wx_url:
                            image_urls.append(wx_url)
                            print(f"      ✅ 已上传图片 {i+1}")
                        else:
                            print(f"      ⚠️ 图片 {i+1} 上传失败")
            
            # Step 3: 转换 Markdown 为 HTML（传入图片URL列表）
            print("   转换内容格式...")
            html_content = self._markdown_to_wechat_html(content, image_urls, theme)
            
            # Step 4: 创建草稿
            print("   创建草稿...")
            result = self._create_draft(
                title=title,
                content=html_content,
                cover_media_id=cover_media_id,
                cookie=cookie,
                token=token
            )
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f'发布失败: {str(e)}'
            }
    
    def _upload_image(self, image_path: str, cookie: str, token: str) -> str:
        """上传图片到微信素材库（用于封面图）"""
        url = f"https://mp.weixin.qq.com/cgi-bin/filetransfer?action=upload_material&f=json&scene=1&writetype=doublewrite&groupid=1&ticket_id=undefined&ticket=&svr_time=0&token={token}&lang=zh_CN"
        
        headers = {
            'Cookie': cookie,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://mp.weixin.qq.com/'
        }
        
        try:
            with open(image_path, 'rb') as f:
                files = {'file': (Path(image_path).name, f, 'image/png')}
                response = self.session.post(url, headers=headers, files=files, timeout=30)
                data = response.json()
                
                if data.get('base_resp', {}).get('ret') == 0:
                    return data.get('content', '')
                else:
                    print(f"      ⚠️ 上传失败: {data.get('base_resp', {}).get('err_msg', '未知错误')}")
        except Exception as e:
            print(f"      ⚠️ 上传异常: {e}")
        
        return None
    
    def _upload_image_for_content(self, image_path: str, cookie: str, token: str) -> str:
        """上传图片到内容中（返回可用于HTML的URL）"""
        # 使用正文素材上传接口
        url = f"https://mp.weixin.qq.com/cgi-bin/filetransfer?action=upload_material&f=json&scene=2&writetype=doublewrite&groupid=1&token={token}&lang=zh_CN"
        
        headers = {
            'Cookie': cookie,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://mp.weixin.qq.com/'
        }
        
        try:
            # 确定文件类型
            ext = Path(image_path).suffix.lower()
            mime_type = 'image/jpeg' if ext in ['.jpg', '.jpeg'] else 'image/png'
            
            with open(image_path, 'rb') as f:
                files = {'file': (Path(image_path).name, f, mime_type)}
                response = self.session.post(url, headers=headers, files=files, timeout=30)
                data = response.json()
                
                if data.get('base_resp', {}).get('ret') == 0:
                    # 返回微信图片URL
                    cdn_url = data.get('cdn_url', '') or data.get('url', '')
                    if cdn_url:
                        return cdn_url
                    # 备用：返回 content 字段
                    return data.get('content', '')
                else:
                    err_msg = data.get('base_resp', {}).get('err_msg', '未知错误')
                    print(f"      ⚠️ 内容图片上传失败: {err_msg}")
        except Exception as e:
            print(f"      ⚠️ 内容图片上传异常: {e}")
        
        return None
    
    def _create_draft(self, title: str, content: str, cover_media_id: str,
                      cookie: str, token: str) -> dict:
        """创建草稿"""
        url = f"https://mp.weixin.qq.com/cgi-bin/operate_appmsg?t=ajax-response&sub=create&type=10&token={token}&lang=zh_CN"
        
        headers = {
            'Cookie': cookie,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': f'https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&isNew=1&type=10&token={token}&lang=zh_CN',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'X-Requested-With': 'XMLHttpRequest'
        }
        
        # 构建表单数据
        data = {
            'token': token,
            'lang': 'zh_CN',
            'f': 'json',
            'ajax': 1,
            'random': str(datetime.now().timestamp()),
            'AppMsgId': '',
            'count': 1,
            'title0': title,
            'content0': content,
            'digest0': content[:100].replace('<p>', '').replace('</p>', ''),
            'fileid0': cover_media_id or '',
            'author0': '',
            'sourceurl0': '',
            'need_open_comment0': 0,
            'only_fans_can_comment0': 0,
        }
        
        try:
            response = self.session.post(url, headers=headers, data=data, timeout=30)
            result = response.json()
            
            if result.get('base_resp', {}).get('ret') == 0:
                return {
                    'success': True,
                    'message': '草稿创建成功！请登录微信公众号后台查看',
                    'app_msg_id': result.get('appMsgId', '')
                }
            else:
                error_msg = result.get('base_resp', {}).get('err_msg', '未知错误')
                if 'invalid session' in error_msg.lower() or 'invalid csrf' in error_msg.lower():
                    error_msg = 'Cookie/Token 已过期，请重新配置'
                return {
                    'success': False,
                    'error': error_msg
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'请求失败: {str(e)}'
            }
    
    def _markdown_to_wechat_html(self, md_content: str, image_urls: list = None, theme_name: str = "斯凯") -> str:
        """将 Markdown 转换为微信公众号 HTML 格式（全元素样式化）"""
        import re
        from themes import get_theme
        
        # 获取主题样式
        styles = get_theme(theme_name)
        
        # 移除图片引用（因为会单独处理）
        content = re.sub(r'!\[.*?\]\(.*?\)\n*', '', md_content)
        
        # 预处理：把正文中独立的 "1. xxx" 格式转成临时标记
        # 避免被 markdown 识别为有序列表
        def mark_section_title(match):
            num = match.group(1)
            title = match.group(2)
            return f'【SECTION_{num}】{title}'
        
        content = re.sub(r'^(\d+)\.\s+(.+)$', mark_section_title, content, flags=re.MULTILINE)
        
        # 基础 Markdown → HTML 转换
        html = markdown.markdown(
            content,
            extensions=['extra', 'tables', 'nl2br']
        )
        
        # ── 样式注入（按照从内到外的顺序）──
        
        # 1. 行内元素
        html = re.sub(r'<strong>', f'<strong style="{styles["strong"]}">', html)
        html = re.sub(r'<em>', f'<em style="{styles["em"]}">', html)
        
        # 2. 标题元素
        html = re.sub(r'<h1>(.*?)</h1>', 
                       lambda m: f'<h1 style="{styles["h1"]}">{m.group(1)}</h1>', html)
        html = re.sub(r'<h2>(.*?)</h2>', 
                       lambda m: f'<h2 style="{styles["h2"]}">{m.group(1)}</h2>', html)
        html = re.sub(r'<h3>(.*?)</h3>', 
                       lambda m: f'<h3 style="{styles["h3"]}">{m.group(1)}</h3>', html)
        
        # 3. 列表元素 — 注入无序列表圆点
        def style_li(match):
            content_text = match.group(1)
            bullet_span = f'<span style="{styles["li_bullet"]}"></span>'
            return f'<li style="{styles["li"]}">{bullet_span}{content_text}</li>'
        
        html = re.sub(r'<li>(.*?)</li>', style_li, html, flags=re.DOTALL)
        html = re.sub(r'<ul>', f'<ul style="{styles["ul"]}">', html)
        html = re.sub(r'<ol>', f'<ol style="{styles["ol"]}">', html)
        
        # 4. 引用块
        html = re.sub(r'<blockquote>', f'<blockquote style="{styles["blockquote"]}">', html)
        
        # 4.1 修复引用块内的段落样式（继承引用块的颜色和字号）
        def fix_blockquote_p(match):
            bq_content = match.group(1)
            # 替换引用块内段落的颜色和字号
            bq_content = re.sub(
                r'color: #333333;',
                'color: #777777;',
                bq_content
            )
            bq_content = re.sub(
                r'font-size: 16px;',
                'font-size: 14.5px;',
                bq_content
            )
            return f'<blockquote style="{styles["blockquote"]}">{bq_content}</blockquote>'
        
        html = re.sub(
            r'<blockquote style="[^"]*">(.*?)</blockquote>',
            fix_blockquote_p,
            html,
            flags=re.DOTALL
        )
        
        # 5. 分隔线
        html = re.sub(r'<hr\s*/?>', f'<hr style="{styles["hr"]}">', html)
        
        # 6. 段落 — 首段使用 p_first 样式
        p_count = [0]  # 用列表来在闭包中修改
        
        def style_paragraph(match):
            p_count[0] += 1
            if p_count[0] == 1 and "p_first" in styles:
                return f'<p style="{styles["p_first"]}">'
            return f'<p style="{styles["p"]}">'
        
        html = re.sub(r'<p>', style_paragraph, html)
        
        # ── 还原并美化编号段落标题 ──
        def style_section_title(match):
            separator_html = f'<div style="{styles["separator"]}"></div>'
            num = match.group(1)
            title = match.group(2)
            full_title = f'{num}. {title}'
            styled_title = f'<p style="display:block; {styles["section_title"]}">{full_title}</p>'
            return separator_html + styled_title
        
        html = re.sub(r'<p style="[^"]*">【SECTION_(\d+)】([^<]+)</p>', style_section_title, html)
        
        # ── 插入配图：在编号段落标题后插入图片 ──
        if image_urls:
            section_pattern = r'(<p style="[^"]*section[^"]*">)([^<]+)(</p>)'
            matches = list(re.finditer(section_pattern, html))
            
            # 倒序插入（避免位置偏移）
            for i, match in enumerate(reversed(matches)):
                img_idx = len(matches) - 1 - i
                if img_idx < len(image_urls):
                    img_url = image_urls[img_idx]
                    img_html = (
                        f'<p style="text-align: center; margin: 20px 0;">'
                        f'<img src="{img_url}" style="{styles["img"]}" alt="配图{img_idx+1}">'
                        f'</p>'
                    )
                    insert_pos = match.end()
                    html = html[:insert_pos] + img_html + html[insert_pos:]
        
        # ── 包装容器 ──
        styled_html = f'<section style="{styles["body"]}">\n{html}\n</section>'
        
        return styled_html


# 测试代码
if __name__ == "__main__":
    publisher = WeChatDraftPublisher()
    
    test_content = """
# 测试文章

这是一篇测试文章的内容。

## 第一部分

这里是第一部分的内容。

## 第二部分

这里是第二部分的内容。
"""
    
    result = publisher.publish_draft(
        title="测试文章",
        content=test_content,
        cover_image=None,
        images=[]
    )
    
    print(f"\n发布结果: {result}")
