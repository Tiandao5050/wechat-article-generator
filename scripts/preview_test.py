#!/usr/bin/env python3
"""生成 HTML 预览文件用于测试排版效果"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from publish_draft import WeChatDraftPublisher
from themes import get_theme

# 创建 publisher 实例（不需要真实配置）
pub = WeChatDraftPublisher.__new__(WeChatDraftPublisher)
pub.config = {}
pub.session = None

test_md = """# 为什么你总觉得忙，但又说不清在忙什么

前几天加完班打车回家，司机师傅突然问了句："你们写字楼的灯怎么每天十点还亮着那么多？"

我愣了一下，下意识想解释点什么，嘴巴张了张，发现自己也回答不上来。忙是真忙，但忙了什么？想了半天，只记得回了一堆消息、开了几个会、改了个方案的第七版。

**这大概就是很多人的常态：一天下来累得不行，但你让他说今天到底推进了什么，他也说不清楚。**

## 你可能不是忙，是被卡住了

我以前一直觉得"忙"就是事情多。后来慢慢发现不对——真正让人疲惫的，不是事情的数量，而是你在每件事上都推不动、又放不下。

举个例子。上周我手上有三件事：一个要跟客户对方案，一个要写内部汇报，还有一个是帮同事审稿。按理说都不算大事，但足足拖了我三天。

为什么？因为方案在等客户那边的反馈，汇报在等数据同事出表格，审稿倒是可以做，但我心里惦记着前两件事，就怎么都静不下来。

> 有个说法我觉得挺准的：让人焦虑的不是工作量，而是"未完成感"。你脑子里同时挂着五六件事，每一件都差那么一步，这种状态比真正干活还耗能。

说白了，**你不是太忙，你是被一堆"等待中"的事情堵住了。**

## 忙和有效率，是两回事

我有个同事，姑且叫她小林。小林每天六点半下班，几乎从不加班，但她负责的项目推进速度比谁都快。

有一次我忍不住问她，你怎么做到的？

她说了一句让我印象很深的话："我每天只问自己一个问题——*今天最重要的那一件事是什么*。做完那件事，其他的能处理就处理，处理不了就明天再说。"

听起来简单到有点敷衍对吧？但你仔细想想，大部分人（包括我），每天的工作方式是这样的：

- 到公司先看邮件，回几封顺手的
- 被拉进一个临时会议
- 出来发现刚才没回的消息又多了十几条
- 赶紧回消息，回完发现一个小时过去了
- 打开昨天没写完的方案，写了两行，又被人@
- 下班前回头一看：今天全在灭火，正事没碰

**你以为你在忙，其实你在被事情推着走。**没有人主动选择了该做什么，大家都在被动应付。

## 几个我自己在用的方法，供参考

也不是什么高级方法论，就是摸索出来的习惯。

1. 每天早上花五分钟想一想，今天最该推进的那一件事

不是列八条待办清单，就是想清楚"如果今天只能做一件事，做哪件？"这个想清楚了，一天的主线就有了。

2. 把"等别人"的事提前踢出去

很多事之所以拖，是因为中间有等人的环节。比如你等数据、等审批、等别人确认。那就把这些"等"的球先踢出去，别攥在手里。先推一下，让球在别人场上跑着，你去做不需要等的部分。

3. 给自己设"关门时间"

每天留一个小时，不看消息、不开会、不回邮件，就专心做那件最重要的事。一开始会觉得很煎熬——总怕漏了什么。坚持几次你就会发现：其实没人因为你一小时没回消息就怎样了。

---

前两天在一个播客里听到一句话，觉得挺有意思的。

主播说："效率的本质不是做更多的事，而是做更少的、对的事。"

这句话我当时听完觉得"嗯挺有道理"，然后就忘了。过了两天，又一次在晚上十点半坐在工位上不知道自己在干嘛的时候，突然想起来了。

嗯……也许问题从来不是"怎么才能忙得更高效"，而是"你有没有停下来想过，哪些忙是不必要的"。

好了，不多说了，我也该关电脑了。明天又是新的一天，但愿不是又一个"忙了一整天但说不清在忙什么"的一天。
"""

html = pub._markdown_to_wechat_html(test_md, [], '斯凯')

# 包装成完整的 HTML 页面（模拟手机屏幕宽度）
full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
    <title>微信公众号排版预览</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            max-width: 375px;
            margin: 0 auto;
            background: #ededed;
            padding: 12px;
            font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif;
        }}
        section {{
            background: #fff;
            border-radius: 8px;
            overflow: hidden;
        }}
        .header {{
            background: #fff;
            padding: 12px 16px;
            margin-bottom: 8px;
            border-radius: 8px;
            text-align: center;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="header">📱 微信公众号排版预览（375px 宽度）</div>
    {html}
</body>
</html>"""

output_path = Path(__file__).parent.parent / 'output' / 'preview.html'
output_path.write_text(full_html, encoding='utf-8')

# 同时输出纯粹的 section HTML（用于粘贴到公众号后台）
paste_path = Path(__file__).parent.parent / 'output' / 'paste_to_wechat.html'
paste_path.write_text(html, encoding='utf-8')

print(f"✅ 预览文件已生成: {output_path}")
print(f"✅ 可粘贴HTML已生成: {paste_path}")
print(f"   请用浏览器打开 preview.html 查看效果")
print(f"   或复制 paste_to_wechat.html 的内容粘贴到公众号后台")
