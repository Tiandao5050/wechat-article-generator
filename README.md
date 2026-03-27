# wechat-article-generator

一个可迁移的微信公众号文章生成 skill：输入主题，生成 Markdown 文章，并可发布到微信草稿箱。

## 适合上传到 GitHub 的结构

本仓库已经忽略以下本地敏感文件或生成产物：

- `.env`
- `wechat_config.json`
- `output/`

## 在另一台电脑使用

1. 克隆仓库
2. 安装依赖：`pip install -r requirements.txt`
3. 复制 `.env.example` 为 `.env`，填写 OpenAI 兼容 API 配置
4. 复制 `wechat_config.example.json` 为 `wechat_config.json`，填写公众号后台的 Cookie/Token
5. 运行：`python scripts/main.py --topic "为什么你越来越忙，却越来越没有成长感？" --no-images --publish`

## 微信发布配置

支持以下三种方式，按优先级读取：

1. 环境变量：`WECHAT_COOKIE` / `WECHAT_TOKEN`
2. 当前目录：`wechat_config.json`
3. 兼容旧方式：`../wechat-article-crawler/config.json`
