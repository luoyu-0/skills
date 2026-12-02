# skill-maker

用于创建或改进 Agent 技能。提供目标场景、代表性请求或现有技能目录，Agent 会交付修改后的技能、调用示例和验证结果。[Agent 入口](../skills/skill-maker/SKILL.md)

## 调用

```text
$skill-maker 根据需求创建技能
```

该技能要求用户主动调用。仓库为 Codex 提供了 `agents/openai.yaml`，并在技能 frontmatter 中配置 Claude Code 的调用限制。实际生效情况以宿主平台测试为准。已启动的创建或改进任务可以继续交流。
