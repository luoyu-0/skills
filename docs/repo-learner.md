# repo-learner

主动调用后，按基础知识、业务模块、流程协作和架构设计四层解释仓库，并生成可下钻的本地学习页面。[Agent 入口](../skills/repo-learner/SKILL.md)

## 调用

```text
$repo-learner 帮我理解当前仓库
```

需要 Python 3.9+，运行依赖为 Python 标准库。Agent 阅读源码后整理带证据的分析，区分团队书面规范、工具规则与观察到的惯例，再生成学习页面。

学习包默认写入目标仓库的 `.repo-learner/`，每次保留独立快照，包含 `index.html`、`guide.md`、`analysis.json` 与状态文件。可直接打开 HTML 离线阅读，也可用技能脚本的 `serve --open` 启动本地预览。是否纳入 Git 由用户决定。

该技能要求用户主动调用。仓库为 Codex 提供了 `agents/openai.yaml`，并在技能 frontmatter 中配置 Claude Code 的调用限制。实际生效情况以宿主平台测试为准。已启动的学习任务可以继续交流。

## 开发验证

以下命令从本仓库根目录运行。

```text
python -m unittest discover -s skills/repo-learner/tests -v
node --check skills/repo-learner/assets/app.js
```

已有 Playwright 和浏览器时，可运行 `node skills/repo-learner/tests/browser.cjs`，通过 `BROWSER_PATH` 指定浏览器。该检查不会下载依赖。[验证记录](../skills/repo-learner/tests/VALIDATION.md)
