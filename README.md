# Agent Skills

本项目收集可复用的 Agent 技能。每个技能放在 `skills/` 下的独立目录中，以 `SKILL.md` 描述适用场景和工作流程，供支持该格式的不同 Agent 使用。

## 现有技能

| 技能 | 简介 |
| --- | --- |
| [git-delivery](./skills/git-delivery/SKILL.md) | 评估并提交 Git 仓库修改、创建 PR，以及结合本地运行效果审核远程 PR。 |
| [skill-maker](./skills/skill-maker/SKILL.md) | 主动调用后创建或改进技能，澄清关键需求并进行验证。 |
| [repo-learner](./skills/repo-learner/SKILL.md) | 主动调用后生成四层知识文档和可下钻的本地仓库学习页面。 |
| [course-mindmap](./skills/course-mindmap/SKILL.md) | 使用 [HTML 模板](./skills/course-mindmap/assets/mindmap.html) 生成可交互的单文件课程导图，支持框选移动和 Markdown 笔记导出。 |

## 如何使用

1. 在 `skills/` 中选择所需技能，阅读其 `SKILL.md`，确认适用场景和操作边界。
2. 按所用 Agent 的要求加载技能目录或 `SKILL.md`。若 Agent 不支持自动发现技能文件，可以将内容作为任务指令提供给它。
3. 确保 Agent 具备任务所需的本地工具和权限。用户的明确要求及目标项目的规范优先于通用技能说明。

不同 Agent 的安装位置和加载方式并不相同，本仓库不依赖某个产品专用的配置路径。让 Agent 参与维护本仓库时，请同时提供 [AGENT.md](./AGENT.md)。

### 主动调用新技能

将整个技能目录（包含 agents、references、assets、scripts 等实际存在的资源）放入所用工具支持的位置。仅克隆本仓库不代表工具已经自动发现技能。

| 平台 | 项目级安装位置 | 调用示例 |
| --- | --- | --- |
| Codex | `.agents/skills/<技能名>/` | `$skill-maker 根据需求创建技能`；`$repo-learner 帮我理解当前仓库` |
| Claude Code | `.claude/skills/<技能名>/` | `/skill-maker 根据需求创建技能`；`/repo-learner 帮我理解当前仓库` |
| 其他 Agent | 按工具自身说明配置 | 明确提供技能入口路径并要求执行 |

两个新技能分别通过 Codex 的 `agents/openai.yaml` 和 Claude Code 的 frontmatter 禁止隐式调用；已启动任务可以继续交流。配置不等同于平台行为实测。依据：[Codex](https://learn.chatgpt.com/docs/build-skills)、[Claude Code](https://code.claude.com/docs/en/skills)。

`repo-learner` 需要 Python 3.9+，仅使用标准库，页面无需联网。它从基础知识、业务模块、流程协作和架构设计四层解释仓库，把团队书面规范、工具规则与观察到的惯例分开标注。Agent 先阅读材料形成带证据的分析，再运行脚本生成页面；文件扫描本身不能完成语义理解。

学习包默认写入目标仓库的 `.repo-learner/`，每次保留独立快照，包含 `index.html`、`guide.md`、`analysis.json` 与状态文件。可直接打开 HTML 离线阅读，或用技能脚本的 `serve --open` 启动本地预览。是否纳入 Git 由用户决定。

### 开发验证

```text
python -m unittest discover -s skills/repo-learner/tests -v
node --check skills/repo-learner/assets/app.js
```

浏览器行为测试为可选开发检查：已有 Playwright 和浏览器时运行 `node skills/repo-learner/tests/browser.cjs`，通过 `BROWSER_PATH` 指定浏览器；测试不会下载依赖。具体结果见 [验证记录](./skills/repo-learner/tests/VALIDATION.md)。技能使用不依赖这些开发工具。

### 课程复习导图

将 `course-mindmap` 的整个目录放到所用工具的技能目录，再提供课程复习范围、讲义或考点。可用 `$course-mindmap 根据这份复习提纲生成导图` 主动调用。

- 按住 Ctrl 和鼠标左键拖出选区，再拖动任一选中卡片即可整组移动。按 Esc 清除选择。
- 展开分支时，新增卡片优先按树中的上下顺序找空位，并保留已有卡片的坐标。
- 切换到「Markdown 笔记」可通过目录跳转并下载 `.md` 文件。思维导图与笔记使用同一份课程数据。首次加载 KaTeX 公式排版需要联网。

## 如何参与贡献

1. 新增技能时，在 `skills/<技能名>/` 下创建 `SKILL.md`；修改现有技能时，保持目录名和内容一致。
2. 在 `SKILL.md` 开头提供 `name` 和 `description`，说明技能何时适用；正文写出可执行的步骤、完成条件和必要的边界。
3. 使用简体中文编写说明，代码和技术专有名词可保留英文。避免绑定单一 Agent 的专用命令；确需依赖特定工具时，说明可替代的通用操作。
4. 更新本页的技能列表，检查链接和 Markdown 格式，并记录实际完成的验证。提交变更前遵循 [AGENT.md](./AGENT.md) 中的仓库规范。

欢迎通过 Issue 说明需求或通过 PR 提交改进。请让一个变更聚焦一个明确目的，并在 PR 中说明背景、主要改动、验证结果和影响。

## 目录结构

```text
.
├── AGENT.md
├── README.md
└── skills/
    ├── course-mindmap/
    │   ├── SKILL.md
    │   └── assets/
    │       └── mindmap.html
    ├── git-delivery/
    │   └── SKILL.md
    ├── skill-maker/
    │   ├── SKILL.md
    │   ├── agents/
    │   └── references/
    └── repo-learner/
        ├── SKILL.md
        ├── agents/
        ├── references/
        ├── assets/
        ├── scripts/
        └── tests/
```

## 许可证

本仓库使用 [MIT License](./LICENSE)。第三方材料适用其各自的许可。
