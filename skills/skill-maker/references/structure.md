# 技能结构参考

每个技能以独立目录存放，名称使用小写字母、数字和连字符。以下是写作骨架，交付时须替换所有占位内容并删除无用章节：

```markdown
---
name: <技能名称>
description: <能力与适用场景>
---

# <名称>

<目标与必要边界>

## 工作流程

<按实际任务组织动作，每个关键动作有可判断的结束条件>

## 验证与交付

<检查方法、交付内容、不可验证时的说明方式>
```

`references/` 只保存按需读取的细节，必须从入口说明何时读取；`scripts/` 放重复执行更可靠的操作；`assets/` 放输出使用的模板或资源。不要为简单技能创建空目录、重复说明或无关测试设施。

## 调用配置

是否显式调用由目标技能需求决定，不能因为创建者仅主动调用就给所有产物添加相同限制。

- Claude Code 显式调用：frontmatter 添加 `disable-model-invocation: true`，使用 `/技能名称`。
- Codex 显式调用：`agents/openai.yaml` 添加 `policy.allow_implicit_invocation: false`，使用 `$技能名称`。
- 允许自动调用时不添加禁用配置；用户明确要求修改策略时才调整已有配置。

两个平台配置各有职责；校验工具应允许已知的平台扩展字段。其他平台由用户显式提供文件并要求执行，不承诺其加载行为。

依据：[Claude Code](https://code.claude.com/docs/en/skills)、[Codex](https://learn.chatgpt.com/docs/build-skills)。实际适配时核对安装版本和对应说明。
