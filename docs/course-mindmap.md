# course-mindmap

将课程复习范围、讲义或考点整理成一个可交互的 HTML 思维导图。安装时复制整个技能目录，模板与技能一起分发。参见 [Agent 入口](../skills/course-mindmap/SKILL.md)和 [HTML 模板](../skills/course-mindmap/assets/mindmap.html)。

## 调用

```text
$course-mindmap 根据这份复习提纲生成导图
```

## 使用导图

- 点击卡片展开或收起，拖动卡片可单独移动，拖动画布空白处可平移。Ctrl + 滚轮或双指捏合可以缩放。
- 按住 Ctrl 和鼠标左键拖出选区，再拖动任一选中卡片即可整组移动。按 Esc 清除选择。
- 展开分支时，新增卡片优先按树中的上下顺序找空位，并保留已有卡片的坐标。
- 切换到「Markdown 笔记」可通过目录跳转并下载 `.md` 文件。导图和笔记使用同一份课程数据。首次加载 KaTeX 公式排版需要联网。
