---
name: wechat-article-generator
description: 根据主题和预设提示词，自动生成专业微信公众号文章；支持 Gemini 生成配图 或 段落配图建议 两种模式，并可保存到本地和微信草稿箱
---

# WeChat Article Generator Skill

根据主题和预设提示词，自动生成专业微信公众号文章。

## ✨ 功能特点

- 📝 **文章生成**：使用 OpenAI 兼容 API，按预设风格直接生成专业公众号文章
- 🖼️ **配图模式可选**：支持 `Gemini 生成图片` 或 `仅生成段落配图建议`
- 💾 **本地保存**：Markdown 格式保存到本地
- 📤 **草稿箱发布**：自动上传到微信公众号草稿箱
- 🎨 **封面生成**：使用 Imagen 生成 2.35:1 比例封面图

## 🚀 快速开始

### 1. 安装依赖

```bash
cd e:\sikaiIP\.skills\wechat-article-generator
pip install -r requirements.txt
```

### 2. 配置凭证

复制 `.env.example` 为 `.env`，至少填入下面两组中的一组：

```env
OPENAI_API_KEY=你的 OpenAI 兼容 API Key
OPENAI_BASE_URL=https://你的服务商/v1
OPENAI_MODEL=你的模型名

# 或者改用 Gemini
GEMINI_API_KEY=你的 Gemini API Key
```

微信 Cookie/Token 支持以下三种方式，按优先级读取：

1. 环境变量 `WECHAT_COOKIE` / `WECHAT_TOKEN`
2. 当前 skill 根目录下的 `wechat_config.json`
3. `wechat-article-crawler/config.json`

### 3. 使用方法

```bash
# 生成文章 + Gemini 生成配图（默认）
python scripts/main.py --topic "如何在AI时代保持深度学习能力" --image-mode gemini

# 生成文章 + 仅输出段落配图建议（不实际出图）
python scripts/main.py --topic "如何在AI时代保持深度学习能力" --image-mode suggestion

# 生成文章并发布到草稿箱
python scripts/main.py --topic "如何在AI时代保持深度学习能力" --image-mode gemini --publish
```

### 配图相关参数

| 参数 | 说明 |
|------|------|
| `--image-mode gemini` | 调用 Gemini 生成段落配图，并生成封面图 |
| `--image-mode suggestion` | 不生成图片，仅在段落后插入“配图建议”文本 |
| `--max-images 3` | 最多处理前 N 个编号段落（默认 3） |
| `--no-images` | 跳过所有配图处理（兼容旧参数） |

## 📁 目录结构

```
wechat-article-generator/
├── SKILL.md              # 使用说明
├── requirements.txt      # Python 依赖
├── .env.example          # 环境变量示例
├── .gitignore            # Git 忽略规则
├── wechat_config.example.json # 微信发布配置示例
├── prompts/
│   └── sikai_style.md    # L先生说风格提示词
├── scripts/
│   ├── main.py           # 主入口
│   ├── generate_article.py   # 文章生成
│   ├── fetch_images.py       # 图片获取（复用现有模块）
│   ├── generate_cover.py     # 封面生成
│   └── publish_draft.py      # 微信发布
└── output/
    ├── articles/         # Markdown 文章
    └── images/           # 图片文件
```

## ⚙️ 配置说明

### 必需配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| `OPENAI_API_KEY` | OpenAI 兼容 API 密钥 | 你的服务商控制台 |
| `OPENAI_BASE_URL` | OpenAI 兼容根地址 | 例如 `https://your-host/v1` |
| `OPENAI_MODEL` | 使用的模型名 | 例如 `gpt-4o-mini` |

### Gemini 回退配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| `GEMINI_API_KEY` | Gemini API 密钥 | [Google AI Studio](https://aistudio.google.com/apikey) |

### 可选配置

| 配置项 | 说明 | 用途 |
|--------|------|------|
| `BING_SEARCH_API_KEY` | Bing 搜索 API | 网络图片搜索 |
| `PEXELS_API_KEY` | Pexels API | 免费素材图片 |

### 微信发布

推荐在 skill 根目录创建 `wechat_config.json`（参考 `wechat_config.example.json`），
或在运行前设置环境变量 `WECHAT_COOKIE` / `WECHAT_TOKEN`。
