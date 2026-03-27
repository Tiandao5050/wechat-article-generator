#!/usr/bin/env python3
"""
文章生成模块
仅使用 OpenAI 兼容 API 生成文章。
支持联网搜索获取最新资料。
"""

import os
import re
from urllib.parse import urlparse
from pathlib import Path

import json
import requests
from dotenv import load_dotenv

# 加载环境变量（从 skill 目录）
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# 清除代理设置，防止本地代理拦截 API 请求
for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']:
    os.environ.pop(proxy_var, None)

try:
    from duckduckgo_search import DDGS
    SEARCH_AVAILABLE = True
except ImportError:
    SEARCH_AVAILABLE = False
    print("⚠️ 联网搜索不可用，请安装: pip install duckduckgo-search")


class ArticleGenerator:
    TRUSTED_NEWS_DOMAINS = {
        'news.qq.com', 'new.qq.com', 'thepaper.cn', 'www.thepaper.cn',
        'xinhuanet.com', 'www.xinhuanet.com', 'cctv.com', 'news.cctv.com',
        'people.com.cn', 'www.people.com.cn', 'chinanews.com.cn', 'www.chinanews.com.cn',
        'cnr.cn', 'www.cnr.cn', 'bjnews.com.cn', 'www.bjnews.com.cn',
        'ifeng.com', 'news.ifeng.com', '163.com', 'news.163.com'
    }
    SECONDARY_NEWS_DOMAINS = {
        'sohu.com', 'www.sohu.com', '36kr.com', 'www.36kr.com',
        'yicai.com', 'www.yicai.com', 'caixin.com', 'www.caixin.com'
    }
    LOW_QUALITY_DOMAINS = {
        'msn.cn', 'www.msn.cn', 'zhidao.baidu.com', 'tieba.baidu.com'
    }
    BLOCKED_DOMAIN_KEYWORDS = {
        'zhipin', 'zhaopin', 'job', 'manhua', 'comic', 'soft', 'download', 'app', 'game'
    }
    """文章生成器"""

    def __init__(self):
        self.prompt_dir = Path(__file__).parent.parent / 'prompts'

        self.openai_api_key = (os.getenv('OPENAI_API_KEY') or '').strip()
        self.openai_base_url = self._normalize_base_url(os.getenv('OPENAI_BASE_URL', '').strip())
        self.openai_model = (os.getenv('OPENAI_MODEL') or 'gpt-5.4').strip()
        self.backend = None

        if self.openai_api_key:
            self.backend = 'openai-compatible'

    def _normalize_base_url(self, value: str) -> str:
        if not value:
            return ''
        value = value.rstrip('/')
        if value.endswith('/chat/completions') or value.endswith('/responses'):
            raise RuntimeError(
                'OPENAI_BASE_URL 应填写 API 根地址，例如 https://your-host/v1，而不是具体接口路径'
            )
        return value

    def load_style_prompt(self, style_name: str = 'sikai_style') -> str:
        prompt_file = self.prompt_dir / f'{style_name}.md'
        if prompt_file.exists():
            return prompt_file.read_text(encoding='utf-8')
        raise FileNotFoundError(f'提示词文件不存在: {prompt_file}')

    def _normalize_search_text(self, text: str) -> str:
        text = (text or '').strip()
        text = re.sub(r'[“”"「」『』]', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip('，。！？；：,!?;: ')

    def _build_search_queries(self, topic: str) -> list[str]:
        normalized = self._normalize_search_text(topic)
        queries = []

        def add_query(value: str) -> None:
            value = self._normalize_search_text(value)
            if value and value not in queries:
                queries.append(value)

        add_query(normalized)

        simplified = re.sub(
            r'(我们需要从中学到什么|我们能学到什么|该怎么看|意味着什么|说明什么|给我们的启示是什么)$',
            '',
            normalized,
        )
        add_query(simplified)

        if '，' in normalized:
            add_query(normalized.split('，', 1)[0])
        if '？' in normalized:
            add_query(normalized.split('？', 1)[0])

        stripped = simplified or normalized
        for suffix in ['老师', '事件', '一事', '这个问题', '这件事']:
            add_query(stripped.replace(suffix, ''))

        if any(keyword in normalized for keyword in ['离世', '去世', '逝世', '身亡', '讣告', '猝死']):
            core = stripped
            for keyword in ['离世', '去世', '逝世', '身亡', '猝死']:
                add_query(core.replace(keyword, '').strip())
            add_query(f'{core} 讣告')
            add_query(f'{core} 最新')

        return queries[:5]

    def _extract_entity_hint(self, topic: str) -> str:
        text = self._normalize_search_text(topic)
        text = re.sub(r'(我们需要从中学到什么|我们能学到什么|该怎么看|意味着什么|说明什么|给我们的启示是什么)$', '', text)
        text = re.sub(r'(离世|去世|逝世|身亡|猝死|讣告)', '', text)
        text = text.replace('老师', '').replace('事件', '').replace('一事', '')
        text = re.sub(r'[，。！？；：,!?;:\s]+', '', text)
        return text.strip()

    def _extract_event_terms(self, topic: str) -> list[str]:
        candidates = ['离世', '去世', '逝世', '身亡', '猝死', '讣告', '回应', '通报', '官宣']
        return [term for term in candidates if term in topic]

    def _extract_domain(self, href: str) -> str:
        if not href:
            return ''
        try:
            return urlparse(href).netloc.lower()
        except Exception:
            return ''

    def _domain_quality_score(self, domain: str) -> int:
        if not domain:
            return 0
        if domain in self.TRUSTED_NEWS_DOMAINS:
            return 4
        if domain in self.SECONDARY_NEWS_DOMAINS:
            return 2
        if domain in self.LOW_QUALITY_DOMAINS:
            return -2
        if any(keyword in domain for keyword in self.BLOCKED_DOMAIN_KEYWORDS):
            return -5
        return 0

    def _score_result_relevance(self, topic: str, result: dict) -> int:
        text = f"{result.get('title', '')} {result.get('body', '')}".strip()
        if not text:
            return 0

        entity_hint = self._extract_entity_hint(topic)
        event_terms = self._extract_event_terms(topic)
        domain = self._extract_domain(result.get('href', ''))
        score = self._domain_quality_score(domain)

        if entity_hint and entity_hint in text:
            score += 4
        elif entity_hint and any(part and part in text for part in [entity_hint[:2], entity_hint[:3], entity_hint[:4]] if len(part) >= 2):
            score += 2

        for term in event_terms:
            if term in text:
                score += 2

        normalized_topic = self._normalize_search_text(topic)
        if normalized_topic and normalized_topic in text:
            score += 2

        if self._looks_like_news_topic(topic) and not event_terms:
            score -= 1

        return score

    def _filter_relevant_results(self, topic: str, results: list[dict]) -> list[dict]:
        if not results:
            return []

        is_news_topic = self._looks_like_news_topic(topic)
        filtered = []
        for result in results:
            score = self._score_result_relevance(topic, result)
            item = dict(result)
            item['_score'] = score
            filtered.append(item)

        filtered.sort(key=lambda item: item.get('_score', 0), reverse=True)

        if is_news_topic:
            strong = [
                item for item in filtered
                if item.get('_score', 0) >= 6 and self._domain_quality_score(self._extract_domain(item.get('href', ''))) >= 2
            ]
            if strong:
                return strong[:8]

        usable = [
            item for item in filtered
            if item.get('_score', 0) >= 3 and self._domain_quality_score(self._extract_domain(item.get('href', ''))) > -5
        ]
        return usable[:8]

    def _looks_like_news_topic(self, topic: str) -> bool:
        return any(keyword in topic for keyword in ['最新', '离世', '去世', '逝世', '发布', '通报', '回应', '讣告', '官宣'])

    def search_topic(self, topic: str, max_results: int = 8) -> str:
        if not SEARCH_AVAILABLE:
            print('   ⚠️ 搜索库未安装，跳过联网搜索')
            return ''

        print(f'   🔍 联网搜索: {topic}')

        try:
            results = []
            seen = set()
            queries = self._build_search_queries(topic)
            is_news_topic = self._looks_like_news_topic(topic)
            with DDGS() as ddgs:
                per_query = max(3, max_results // max(1, len(queries)))
                for query in queries:
                    if is_news_topic:
                        try:
                            for result in ddgs.news(query, region='cn-zh', max_results=per_query):
                                href = result.get('url', '') or result.get('href', '')
                                title = result.get('title', '')
                                body = result.get('body', '') or result.get('excerpt', '')
                                item = {'title': title, 'body': body, 'href': href}
                                key = href or title
                                if not key or key in seen:
                                    continue
                                seen.add(key)
                                results.append(item)
                                if len(results) >= max_results:
                                    break
                        except Exception:
                            pass

                    if len(results) < max_results:
                        text_regions = ['cn-zh', 'wt-wt'] if is_news_topic else ['cn-zh']
                        for region in text_regions:
                            try:
                                for result in ddgs.text(query, region=region, max_results=per_query):
                                    href = result.get('href', '')
                                    title = result.get('title', '')
                                    key = href or title
                                    if not key or key in seen:
                                        continue
                                    seen.add(key)
                                    results.append(result)
                                    if len(results) >= max_results:
                                        break
                            except Exception:
                                continue
                            if len(results) >= max_results:
                                break

                    if len(results) >= max_results:
                        break

            results = self._filter_relevant_results(topic, results)

            if not results:
                print('   ⚠️ 未找到搜索结果')
                return ''

            formatted = []
            for index, result in enumerate(results, 1):
                title = result.get('title', '')
                body = result.get('body', '')
                source = result.get('href', '')
                formatted.append(f'[{index}] {title}\n{body}\n来源: {source}')

            search_text = '\n\n'.join(formatted)
            print(f'   ✅ 找到 {len(results)} 条相关结果')
            return search_text
        except Exception as exc:
            print(f'   ⚠️ 搜索失败: {exc}')
            return ''

    def _build_openai_messages(self, style_prompt: str, user_message: str) -> list:
        return [
            {'role': 'system', 'content': style_prompt},
            {'role': 'user', 'content': user_message},
        ]

    def _extract_content_from_response(self, raw_text: str) -> str:
        raw_text = (raw_text or '').strip()
        if not raw_text:
            return ''

        if raw_text.startswith('{'):
            data = json.loads(raw_text)
            choices = data.get('choices') or []
            if choices:
                message = (choices[0] or {}).get('message') or {}
                return (message.get('content') or '').strip()
            return ''

        parts = []
        for line in raw_text.splitlines():
            line = line.strip()
            if not line.startswith('data:'):
                continue
            payload = line[5:].strip()
            if not payload or payload == '[DONE]':
                continue
            try:
                data = json.loads(payload)
            except json.JSONDecodeError:
                continue
            for choice in data.get('choices') or []:
                delta = choice.get('delta') or {}
                content = delta.get('content')
                if content:
                    parts.append(content)
                message = choice.get('message') or {}
                if message.get('content'):
                    parts.append(message['content'])
        return ''.join(parts).strip()

    def _generate_with_openai(self, style_prompt: str, user_message: str, temperature: float, max_tokens: int) -> str:
        if not self.openai_api_key:
            raise RuntimeError('OpenAI API 未配置，请设置 OPENAI_API_KEY')

        url = f"{self.openai_base_url or 'https://sparkcode.top/v1'}/chat/completions"
        payload = {
            'model': self.openai_model,
            'messages': self._build_openai_messages(style_prompt, user_message),
            'temperature': temperature,
            'max_tokens': max_tokens,
            'stream': False,
        }
        response = requests.post(
            url,
            headers={
                'Authorization': f'Bearer {self.openai_api_key}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=180,
        )
        response.raise_for_status()
        content = self._extract_content_from_response(response.text)
        if not content:
            raise RuntimeError(f'服务端返回了空 completion：{response.text[:500]}')
        return content

    def _extract_plain_text(self, markdown_content: str) -> str:
        import re
        text = re.sub(r'[#*`\[\]()>-]', '', markdown_content)
        text = re.sub(r'\n\s*\n', '\n', text)
        return text.strip()

    def generate(self, topic: str, style: str = 'sikai_style', search: bool = True) -> dict:
        if self.backend is None:
            raise RuntimeError('未找到可用的文本生成配置。请在 .env 中配置 OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL。')

        style_prompt = self.load_style_prompt(style)

        search_context = ''
        if search:
            print('\n📡 Step 0: 联网搜索相关资料')
            search_context = self.search_topic(topic)

        if search_context:
            user_message = f"""【文章主题】：{topic}

【联网搜索到的最新资料】（请参考这些真实信息来写文章，确保事实准确）：

{search_context}

---

请根据以上风格要求和搜索到的真实资料，生成一篇完整的公众号文章。
注意：
1. 上述资料已由系统筛选为与主题直接相关，你不要再向用户索要更多信源，也不要输出“无法核实”“换个主题”“我不能写”等元说明。
2. 必须直接输出完整文章，目标 2800-3500 字，不得只写摘要、说明或风险提示。
3. 事实部分必须基于搜索结果；如细节仍存在不确定性，只能用“据公开报道”“据讣告信息显示”等谨慎表述处理，不能拒绝写作。
4. 如果搜索资料中多条结果指向同一事件，应把它视为可写作的公开信息背景。"""
        else:
            user_message = f"""【文章主题】：{topic}

请根据以上要求，生成一篇完整的公众号文章。"""

        print('\n🤖 正在生成文章...')
        print(f'   主题: {topic}')
        print(f'   风格: {style}')
        print(f'   引擎: {self.backend}')
        if self.backend == 'openai-compatible':
            print(f'   模型: {self.openai_model}')
            print(f'   Base URL: {self.openai_base_url or "默认官方地址"}')
        else:
            print(f'   模型: {self.gemini_model_name}')
        print(f'   联网搜索: {"已获取资料" if search_context else "无"}')

        content = self._generate_with_openai(
            style_prompt=style_prompt,
            user_message=user_message,
            temperature=0.9,
            max_tokens=12000,
        )

        title = topic
        lines = content.strip().split('\n')
        for line in lines:
            line_stripped = line.strip()
            if line_stripped.startswith('```') or not line_stripped:
                continue
            if line_stripped.startswith('# '):
                title = line_stripped.replace('# ', '').strip()
                break

        plain_text = self._extract_plain_text(content)
        summary = plain_text[:150] + '...' if len(plain_text) > 150 else plain_text

        print('✅ 文章生成完成')
        print(f'   标题: {title}')
        print(f'   字数: {len(plain_text)}')

        return {
            'title': title,
            'content': content,
            'summary': summary,
            'word_count': len(plain_text),
            'topic': topic,
            'style': style,
            'backend': self.backend,
        }

    def suggest_image_for_section(self, section_title: str, section_content: str) -> str:
        fallback = f'插入与「{section_title}」相关的概念配图，突出本段核心观点。'
        if self.backend is None:
            return fallback

        prompt = f"""
你是一名微信公众号编辑，请为下面段落给出 1 条配图建议。

要求：
1. 必须以“插入”开头。
2. 明确图片类型（书籍/人物/事件/概念图/数据图/场景图等）。
3. 一句话，20-45 字，不要换行，不要 Markdown，不要编号。

段落标题：{section_title}
段落内容：{section_content[:350]}
"""

        try:
            text = self._generate_with_openai(
                style_prompt='你是一名微信公众号编辑，请只输出一句配图建议。',
                user_message=prompt,
                temperature=0.5,
                max_tokens=120,
            )

            text = ' '.join(text.replace('\n', ' ').split())
            text = text.lstrip('-*0123456789.）) ')
            if not text:
                return fallback
            if not text.startswith('插入'):
                text = f'插入{text}'
            return text
        except Exception as exc:
            print(f'   ⚠️ 配图建议生成失败: {exc}')
            return fallback


if __name__ == '__main__':
    generator = ArticleGenerator()
    result = generator.generate(topic='如何在 AI 时代保持深度学习能力', style='sikai_style', search=False)
    print(result['title'])
