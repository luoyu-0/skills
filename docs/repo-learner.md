# repo-learner

主动调用后，从仓库提取业务流程和可迁移的做法，直接生成 Markdown 学习指南。[Agent 入口](../skills/repo-learner/SKILL.md)

## 调用

```text
$repo-learner 帮我理解当前仓库
```

指南默认写入目标仓库的 `.repo-learner/guide.md`，也可指定保存位置。执行过程只读目标仓库并写入指南文件，不修改项目代码；是否将指南纳入 Git 由用户决定。文档按使用者完成任务的过程组织章节，附带源码路径依据以及 Mermaid 阅读路线和业务流程图。使用支持 Mermaid 的 Markdown 阅读器可查看图示。

主动调用由技能说明约定，实际触发行为取决于宿主 Agent。已启动的学习任务可以继续交流。
