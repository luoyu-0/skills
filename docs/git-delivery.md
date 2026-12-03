# git-delivery

用于提交仓库修改、创建 PR 或审核远程 PR。[Agent 入口](../skills/git-delivery/SKILL.md)

## 调用示例

```text
$git-delivery 检查并提交本轮改动
$git-delivery 将这个分支提交为 PR，并说明已运行的验证
$git-delivery 审核这个 PR，先给我评论草稿
```

提交任务可明确要包含的改动。创建 PR 时可提供目标分支和关联 Issue。审核时提供 PR 链接，Agent 会先交付审核结论和评论草稿，经确认后再发布远程评论。

新建交付分支按任务类型命名，例如 `fix/auth-token-refresh`。提交消息和 PR 标题采用 Conventional Commits 风格，例如 `fix(auth): 修复令牌刷新失败`。
