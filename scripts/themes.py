"""
微信公众号文章主题模板库
精美排版样式 — 支持全元素样式化
"""

# 斯凯定制主题（精致商务 · 职场表达）
THEMES = {
    "斯凯": {
        "name": "斯凯",
        "description": "斯凯专用主题 - 精致商务 · 职场表达",

        # ── 容器 ──
        "body": (
            'font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", '
            '"Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", sans-serif; '
            'font-size: 16px; line-height: 1.92; color: #243447; '
            'padding: 18px 24px 34px; letter-spacing: 0.25px; '
            'word-break: break-word; background: #ffffff;'
        ),

        # ── 段落（商务长文：靠留白提升高级感）──
        "p": (
            'margin: 18px 0; text-align: justify; color: #243447; '
            'font-size: 16px; line-height: 1.92; '
            'letter-spacing: 0.25px;'
        ),

        # ── 首段（导语卡片）──
        "p_first": (
            'margin: 10px 0 26px; padding: 14px 16px; '
            'text-align: justify; color: #5f6c80; '
            'font-size: 15px; line-height: 1.95; '
            'letter-spacing: 0.2px; background: #f7f9fc; '
            'border-left: 3px solid #b08b57; border-radius: 0 8px 8px 0;'
        ),

        # ── 文章标题 h1 ──
        "h1": (
            'font-size: 24px; font-weight: 700; color: #13233a; '
            'text-align: center; margin: 6px 0 22px; padding: 0 4px 18px; '
            'letter-spacing: 1px; line-height: 1.55; '
            'border-bottom: 1px solid #dce2ea;'
        ),

        # ── 二级标题 h2（商务横切感）──
        "h2": (
            'font-size: 19px; font-weight: 700; color: #1b2b45; '
            'margin: 42px 0 18px; padding: 9px 0 9px 14px; '
            'border-left: 4px solid #b08b57; '
            'background: linear-gradient(to right, #f7f9fc, #ffffff); '
            'line-height: 1.65; letter-spacing: 0.4px;'
        ),

        # ── 三级标题 h3 ──
        "h3": (
            'font-size: 17px; font-weight: 700; color: #243447; '
            'margin: 30px 0 14px; '
            'line-height: 1.65;'
        ),

        # ── 加粗（重点强调）──
        "strong": (
            'color: #13233a; font-weight: 700;'
        ),

        # ── 斜体/强调（商务感细线强调）──
        "em": (
            'color: #6b7788; font-style: normal; '
            'border-bottom: 1px solid #d8c19a; padding-bottom: 1px;'
        ),

        # ── 编号段落标题（更像咨询报告章节）──
        "section_title": (
            'font-size: 17px; font-weight: 700; color: #1b2b45; '
            'margin: 36px 0 16px; padding: 10px 14px; '
            'border-left: 4px solid #b08b57; border-radius: 0 8px 8px 0; '
            'background: linear-gradient(to right, #f7f9fc, #ffffff); '
            'line-height: 1.65; text-indent: 0;'
        ),

        # ── 引用块（商务卡片）──
        "blockquote": (
            'background: #f6f8fb; border-left: 3px solid #b08b57; '
            'padding: 16px 18px; margin: 24px 0; color: #5d697b; '
            'font-size: 14.5px; line-height: 1.9; border-radius: 0 8px 8px 0; '
            'text-indent: 0;'
        ),

        # ── 无序列表 ──
        "ul": (
            'margin: 18px 0; padding-left: 0; list-style: none;'
        ),

        # ── 有序列表 ──
        "ol": (
            'margin: 18px 0 18px 6px; padding-left: 24px; color: #243447;'
        ),

        # ── 列表项 ──
        "li": (
            'margin: 10px 0; padding-left: 20px; position: relative; '
            'font-size: 15.5px; line-height: 1.9; color: #243447; '
            'text-indent: 0;'
        ),

        # ── 列表圆点 ──
        "li_bullet": (
            'display: inline-block; width: 5px; height: 5px; '
            'background: #b08b57; border-radius: 50%; '
            'position: absolute; left: 0; top: 12px;'
        ),

        # ── 分隔线 ──
        "hr": (
            'border: none; height: 1px; margin: 38px auto; '
            'background: #dfe5ed; max-width: 100%;'
        ),

        # ── 图片 ──
        "img": (
            'max-width: 100%; height: auto; border-radius: 10px; '
            'margin: 16px 0; border: 1px solid #e7ebf1;'
        ),

        # ── 段落间分隔装饰（商务金线）──
        "separator": (
            'display: block; width: 38px; height: 3px; margin: 42px auto 28px; '
            'background: linear-gradient(to right, #b08b57, #d2bb94); border-radius: 999px;'
        ),

        # ── 文末签名区域 ──
        "footer": (
            'text-align: center; color: #93a0af; font-size: 13px; '
            'margin-top: 42px; padding-top: 20px; '
            'border-top: 1px solid #ebeff4; line-height: 1.8;'
        ),

        # ── 图片说明文字 ──
        "caption": (
            'text-align: center; color: #8f9aaa; font-size: 12px; '
            'margin: -2px 0 18px; line-height: 1.6; text-indent: 0;'
        ),
    },
}


def get_theme(theme_name: str) -> dict:
    """获取指定主题"""
    return THEMES.get(theme_name, THEMES["斯凯"])


def list_themes() -> list:
    """列出所有可用主题"""
    return [
        {"name": t["name"], "description": t["description"]}
        for t in THEMES.values()
    ]
