# 分析数据契约 v1

以 `assets/example.json` 为完整教学示例，字段名保留英文，解释内容使用用户语言。example 对应 `tests/fixtures/shop/`，不能直接套用到其他仓库。

## 顶层

| 字段 | 类型与意义 |
| --- | --- |
| schema_version | 固定为 1 |
| repository | name、summary 和 snapshot |
| coverage | included、excluded 两个文本数组，描述实际阅读范围 |
| questions | 待确认问题的文本数组 |
| reading_order | 推荐阅读顺序，引用下列实体 ID |
| modules | 主要职责模块 |
| topics | 分层知识条目 |
| flows | 流程或时序图 |
| designs | 设计专题 |
| evidence | 证据 |
| relations | 模块间关系 |

所有数组均必填，可为空；modules 至少一个。所有实体 ID 全局唯一，以小写字母开头，仅含小写字母、数字和连字符，避开 home、coverage、main、layer-* 等页面路由。关系、模块 ID、证据 ID 必须引用存在的正确类型实体。

snapshot 必须使用脚本生成的真实对象：captured_at、commit（可为 null）、branch、worktree、files（相对路径到 SHA-256）、includes（显式补充文件数组）。用 snapshot 命令生成后，Agent 将整个对象原样放入 repository.snapshot。构建前核对指纹；变化后重新检查结论，再获取新快照。

## 实体

- modules：id、title、summary、entrypoints（相对文件路径数组）。
- topics：id、title、layer、body、module_ids、evidence_ids、status；可选 convention。
- flows：id、title、summary、module_ids、evidence_ids、status、kind、nodes、edges。
- designs：id、title、module_ids、evidence_ids、status、problem、implementation、idea、benefits、costs、boundaries、learning（文本数组）。
- evidence：id、path、status，以及 start_line（可选 end_line）或 symbol；可选 excerpt。行号从 1 开始，路径位于仓库内且在快照中。摘录必须与文件一致。

layer 使用 foundation、modules、flows、design。status 使用 confirmed、inferred、unverified。convention 使用 documented、enforced、observed，分别表示文档规范、工具规则、观察惯例。所有正文按纯文本处理，换行保留，不支持嵌入 HTML 或执行脚本。

已确认或推断的知识、流程、设计、关系必须至少有一个 evidence_ids；缺证据的待确认结论应说明缺口。存在证据不代表已证明结论，Agent 仍须核对因果和上下文。

## 图示

relations 的每条边：from、to（模块 ID）、label、status、evidence_ids。

flows.kind 为 flow 或 sequence。nodes 中每个节点含 id、label，可选 module_id（提供下钻链接）；节点 ID 在该流程内唯一。edges 格式同 relations，但端点引用流程内节点。flow 的数组顺序用于排布，sequence 的 edges 顺序就是消息时序。标签说明具体动作，不能仅用“调用”掩盖业务含义。

节点用于表达局部关系；长图应拆成多个相关流程。主页面和 Markdown 从同一数据生成，禁止单独维护一份手写网页分析。

## 命令与退出状态

在任意工作目录使用脚本绝对路径：

```text
python <技能目录>/scripts/learner.py snapshot --repo <仓库> --out <仓库>/.repo-learner/source.json
python <技能目录>/scripts/learner.py validate <分析JSON> --repo <仓库>
python <技能目录>/scripts/learner.py build <分析JSON> --repo <仓库>
python <技能目录>/scripts/learner.py check <快照目录> --repo <仓库>
python <技能目录>/scripts/learner.py serve <快照目录> --open
```

成功为 0，输入或构建失败为 1，check 检测到过时为 2。缺少模块某层知识以 warning 返回，并在页面覆盖说明中可见；Agent 必须补充或解释不能覆盖的原因，不以校验成功宣称知识覆盖完整。

build 输出独立目录，包含 index.html、guide.md、analysis.json、status.json。未完成目录带 `.pending` 后缀；状态为 building 或 failed，不可启动预览。完整目录不会被后续构建覆盖。

serve 默认端口为 0，由系统分配；指定端口被占用时自动换空闲端口。Ctrl+C 停止；后台启动时由宿主记录进程并停止该进程。也可直接打开 index.html 离线浏览。页面不向仓库服务器请求源文件，仅显示已选取的证据。
