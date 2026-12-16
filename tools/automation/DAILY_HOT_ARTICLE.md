# 每日 21:00 热门主题文章 · 运行手册

> 适用：DSH 自动化任务「每晚 21:00 · 热门主题文章与发布」。
> 工作目录：`E:\home\phoenixlucky.github.io`；时区：Asia/Shanghai；最近更新：2026-12-16。
> 本手册是无人值守运行的作业令。每次先完整阅读本文、`AGENTS.md`、`MEMORY.md`，再读 `tools/daily_articles.json` 与 `tools/automation/state.json`。若工作目录、手册或关键脚本缺失，停止并报告，不要凭记忆发布。

## 一、任务与成功标准

每个运行日北京时间 21:00，完成一轮「发现热门信号 → 多源核实 → 原创中文写作 → 静态站生成 → 质量校验 → Git 提交与推送 → 线上核对 → 记录结果」。每日最多发布 1 篇，目标约 2000–3500 个汉字正文；质量、真实与站点完整性优先于凑数。

- **选题相关**：限本站技术、数据、AI、Web、电商、金融经济、思考学习等主题；优先与普通读者或从业者当下决策有关的新进展、新工具、新研究、新规则或值得解释的新现象。
- **热门可证**：优先运行日前 72 小时内的事件。至少打开并核实 2 个直接来源，其中至少 1 个是一手来源（官方公告、发布说明、论文原文、监管/公司披露等）；另 1 个可以是独立可信报道或可复核的社区热度记录。记录你真正看到的来源、日期、链接和热度读数，不编造「全网刷屏」「排名第一」。
- **文章成立**：不能只是把新闻摘要拼起来。给出背景、关键事实、机制解释、影响与局限、读者可用的判断框架或行动清单。事实、来源方说法与本站分析要分开写；预测必须标为预测。
- **发布完整**：只有新文章进入生成器并能从首页、归档、搜索索引找到，离线审计新文章零错误零提示，提交已快进推送且远端可达，才算完成。GitHub Pages 若仍在构建，如实报告「已推送，线上待刷新」，不要谎称已验证上线。
- **宁缺毋滥**：网页检索不可用、候选只有传闻、来源打不开、证据不足、校验失败时，不发布。写明失败阶段、原因、已保留的文件和下一步。不得用旧闻冒充今日热门，不得虚构一次「成功发布」。

## 二、文件权责

| 位置 | 用途 |
|---|---|
| `tools/daily_articles.json` | 定时新增文章的**唯一正文数据源**，顶层 JSON 数组，只追加。生成器读取后自动生成文章页、首页卡、归档、分类/标签、相关阅读、搜索索引。 |
| `tools/automation/state.json` | 已进入发布提交的每日文章台账；`articles` 只追加。发布前先查当日与近期同题。 |
| `.cache/daily-hot/YYYY-MM-DD/` | 本地被忽略的运行目录：草稿、审计 JSON、命令日志、结果 `result.json`。不放密钥，不提交。 |
| `tools/automation/DAILY_HOT_ARTICLE.md` | 本手册，不随每日文章修改。 |

不要直接改历史 `2025/.../index.html`，不要改 `tools/recovered_articles.json` 中的 53 篇备份稿，不要把新稿塞进 Halo 恢复数据。每日新稿只进 `daily_articles.json`。`AGENTS.md`、`MEMORY.md` 是本地协作记录，已被忽略；不要把它们加入暂存区。

## 三、开跑前检查

以下命令在 PowerShell 中用 `workdir` 指到仓库；Python 一律 UTF-8 读写。

1. 取当前北京时间，例如 `python -X utf8 -c "from datetime import datetime; from zoneinfo import ZoneInfo; print(datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds'))"`，记下日期 `YYYY-MM-DD` 与时间，建运行目录。
2. 查重：若 `state.json` 的 `articles` 已有今天日期，或 `daily_articles.json` 已有今天文章，说明今天已执行过，直接汇报已有标题与链接，不重复写、不重复推。不要删除台账来重跑。
3. 查工作树：`git status --short --branch`。必须无已修改/未跟踪的受管文件（`.cache` 被忽略，不显示）。若一开始就脏、处于 detached HEAD、有未完成合并或本地分支与 `origin/main` 不一致，不覆盖、不清理用户改动，记录并停止。
4. `git -c http.sslBackend=openssl -c http.sslVerify=true fetch origin`，比较 `git rev-parse HEAD` 与 `git rev-parse origin/main`。落后且工作树干净时可用 `git merge --ff-only origin/main` 同步并重读数据；本地领先或分叉时停止，绝不强推或改写历史。
5. 确认 `python tools/audit_articles.py` 可运行、`daily_articles.json` 是可解析数组。若本轮开始后才发现异常，只回滚本轮自己改的文件。

Git 提交身份与 GitHub CLI 登录已配置。凭据只在系统密钥存储/Git 凭据管理器和 `gh auth status`（该命令会脱敏）中使用；**不要**把 token、`gh auth token` 输出、`.credentials` 内容写入任何文件、命令行日志、文章或最终答复。若默认 HTTPS 推送报证书/凭据错误，临时使用 `git -c http.sslBackend=openssl -c http.sslVerify=true push origin main`；仍遇凭据管道问题，才在该条进程参数中用 `$(gh auth token)` 生成临时 `http.extraHeader`，不落盘、不全局配置。

## 四、发现热点与选题

用本会话当前可用的浏览器/搜索 MCP 工具真实联网。先看当天或最近 72 小时，尽量交叉检查中文与英文一手信息。可从这些入口出发并按候选追到原始来源（入口不可用不代表事件不热，需换入口核实）：

- 技术/AI/开发：Hacker News 首页与 Show HN、GitHub Trending、主要 AI 实验室与云厂商官方博客/发布说明、Hugging Face 趋势与论文页、权威技术媒体和开源项目 release notes。
- 数据/Web/电商：官方框架与数据库版本说明、开发者大会资料、主要平台面向商家/开发者的规则或产品更新、可信行业报道。
- 金融/经济/商业：央行/统计机构/交易所/公司投资者关系的一手公告，加上独立可信媒体对同一事实的报道。只做机制与影响解释，不给买卖信号、目标价或收益保证。
- 学习/思考/写作：可核实的新研究、教育或出版行业重要变化、权威机构报告。纯语录、无来源的「热搜感悟」不算热门内容。

对每个候选快速打分：时效（越近越好）、与本站读者相关度、公众/社区讨论的可观察证据、可解释的增量价值、核实成本与风险。**选定前写下** `topic_key`、一句话核心事实、目标读者、预期贡献，以及 `trend_evidence`：每条含 `source`、`url`、`observation`、`observed_at`。热度指标只写当时实际观察值（如某时位于 Hacker News 首页、GitHub Trending 某语言榜、官方公告发布时间、主要媒体报道量等）；没有读到具体名次/数字就不写名次/数字。

排除：未证实爆料与传闻、标题党与营销通稿、煽动性冲突、隐私八卦、荐股或交易喊单、医疗/法律个别建议、需要访问付费墙却无法核实核心事实的报道。若只是旧话题被二次搬运，不用；与 `daily_articles.json`、`state.json` 或近 14 天已发热点属同一事件的不同写法也不做。旧 65 篇只作背景查重，不把它们当今日新闻。

## 五、核实与写作

### 5.1 证据

- 搜索摘要只能作线索，必须打开原文读取上下文。优先官方一手来源；对关键数字、版本号、生效日期、引述原文至少核对原出处。独立报道与一手来源冲突时写清差异，不能择一当定论；无法解释则换题。
- 每个最终写入 `sources` 的来源含 `title`、`publisher`、`url`、`published`、`accessed`。`url` 用干净的 http/https 原文链接，去掉 `utm_*`、`srsltid` 等跟踪参数；`published` 写来源明确给出的时间/日期，`accessed` 写本次实际打开的北京时间。打不开或找不到发布时间的页面不拿来证明「今日新发生」。
- arXiv 等预印本要注明「预印本，尚未见同行评审」，不能写成已公认结论。公司宣称写成「某公司表示/发布」，不要替它保证效果。论文指标注明测试条件，不能外推为万能。
- 文内对关键事实就近给出带链接的出处，文末设「参考来源」列出来源标题、方便读者复核；不要复制大段原文或整段翻译，引文短而准确并标明出处。
- 涉及本站实测/教程证据：只有本轮在安全隔离环境实际运行并保存输出，才可写「实测通过」；仅读官方文档就写「据官方文档」，未在所有平台验证要说明边界。无法实跑就不写成实操教程，改为解释性评论。

### 5.2 正文

目标 2000–3500 个汉字（不含代码和来源列表），清晰有价值，不凑字数。可用结构：引子点出发生了什么与为何现在值得读 → 4–6 个有信息量的 `h2` 小节（必要时 `h3`）→ 风险/争议/适用边界 → 对读者可执行的下一步或判断清单 → 参考来源。标题准确、具体、不标题党，建议 12–32 字；不同标题文字必须唯一，以免目录锚点或搜索混淆。`excerpt`/`summary` 用 50–100 字平实概括核心事实与价值，不写「震惊」或空洞口号。

用原创中文表达，不洗稿、不伪装亲历、不编造采访或测试。解释技术机制可用生活类比但标明是类比。不要输出投资、法律或医疗个别建议。文末参考来源前放一段透明编辑说明，例如：

> 编辑说明：本文由本站自动化编辑流程根据公开资料整理，事实、来源方说法与本站分析已作区分；内容仅供交流，不构成投资、法律或医疗建议。

### 5.3 写入数据

先写 `.cache/daily-hot/YYYY-MM-DD/draft.json`（单个对象）并用脚本检查可解析，再追加到 `tools/daily_articles.json`。字段如下，`sources`、`topic_key`、`trend_evidence` 会随数据保留供审计，生成器其余字段自动组装：

```json
{
  "title": "准确且唯一的标题",
  "date": "2026-12-16",
  "updated": "2026-12-16",
  "publishedAt": "2026-12-16T21:00:00+08:00",
  "updatedAt": "2026-12-16T21:00:00+08:00",
  "excerpt": "50–100字摘要，纯文本。",
  "summary": "卡片摘要，可与 excerpt 相同。",
  "categories": ["AI与新技术"],
  "tags": ["AI", "Agent"],
  "html": "<p>导语……</p><h2>一、发生了什么</h2><p>……</p>",
  "topic_key": "event-slug-or-short-phrase",
  "sources": [
    {"title": "原文标题", "publisher": "发布方", "published": "2026-12-16", "accessed": "2026-12-16T21:10:00+08:00", "url": "https://example.com/clean-link"}
  ],
  "trend_evidence": [
    {"source": "实际观察的入口", "observation": "实际读到的热度信号", "observed_at": "2026-12-16T21:05:00+08:00", "url": "https://example.com/observed"}
  ]
}
```

约束：

- `date` 为实际运行日（北京时间），`updated` 不早于 `date`；`publishedAt`/`updatedAt` 用带 `+08:00` 的真实撰写时间，不伪造未来时间。
- `categories` 只能选一个**现有主分类**：`AI与新技术`、`编程基础`、`Web开发`、`数据分析与可视化`、`金融与经济`、`电商与推广`、`思考与写作`、`学习与资料`。第一个决定文章图标色，不新建分类。`tags` 1–5 个，优先复用 `search-index.json` 中已有标签；确需新标签时最多 1 个，不含空格、斜杠、问号、井号、百分号。
- `html` 是正文片段，不放 `<html>/<body>`、`h1`、`script/style/iframe/form/object/embed`、事件属性或 `javascript:` 链接。只用语义标签：`p`、`h2`、`h3`、`ul/ol/li`、`strong/em`、`blockquote`、`a`、`code`、`table` 等。代码块写 `<pre><code class="language-python">…</code></pre>`，其中 `<`、`>`、`&` 要 HTML 转义。标题不写重复文字；不要留裸 Markdown 符号、星号或 MathJax 公式。图片非必需，优先不引用外站图片，避免防盗链与版权问题。
- 至少 2 条 `sources` 是真实打开过的直接来源；`sources` 的 `url` 也应为正文参考来源里列出的可访问链接。`trend_evidence` 至少 1 条且忠实于观察。别把搜索页当唯一来源。

## 六、生成、校验与提交

从干净状态开始；以下步骤的修改都应属于本轮。先备份 `daily_articles.json` 与 `state.json` 到运行目录，追加草稿后立即跑生成器。

1. **生成**：`python tools/restyle_subpages.py`。应成功输出 `65 + 每日已发布数` 篇文章，搜索索引为文章数 + 5，且新稿出现在列表最前；自动写入新文章页、首页、归档、分类/标签页、`content.json`、`search-index.json`、`js/reading-catalog.js` 等。不要手改这些产物。
2. **离线审计**：`python tools/audit_articles.py --json .cache/daily-hot/YYYY-MM-DD/audit.json`。退出码必须 0、`hard_errors` 为空；报告中 `title` 等于新稿标题的 warnings 必须为空。既有历史稿的提示不属本轮，不要擅自改旧稿来消警。若出现 `pipeline-count`、目录锚点、链接、残留标记、新稿 warning 等，修复数据或正文后重生成。
3. **独立抽查**：检查新生成文章页存在且含唯一可见标题、正确 canonical、编辑说明和参考来源。对正文引用的每个外部链接确认本轮实际打开或 HTTP 可达；抓取被 403 不等于死链，但也别在未打开时声称核实。用脚本统计实际中文字符是否达到目标，不靠估计。确认 `git diff --check` 无空白错误；检查完整 diff 中无 token、口令、私密路径、未核实绝对断言、原始跟踪参数、意外脚本或与本轮无关文件。新稿未通过则不得用提交「先上线再修」。
4. **更新台账**：仅在本轮本地校验通过后，把记录追加到 `state.json` 的 `articles`：`{"date": 运行日期, "title": 标题, "url": "https://phoenixlucky.github.io" + 生成器实际文章链接, "topic_key": ..., "sources": [来源 URL...]}`。`url` 可从 `js/reading-catalog.js` 新标题对应项取。不要改旧记录。
5. **暂存并复核**：`git status --short`、`git diff --stat`、`git diff --cached --check`。只暂存本轮站点产物、`tools/daily_articles.json`、`tools/automation/state.json`；`git diff --cached --name-only` 不应有缓存、凭据、旧稿备份或本地记录。提交信息用 `Publish daily hot article YYYY-MM-DD: <短标题>`。
6. **推送前再核对**：`git -c http.sslBackend=openssl fetch origin`，确认父提交就是 `origin/main` 且本地只领先 1 个本轮提交（`git rev-list --left-right --count origin/main...HEAD` 为 `0 1`）。然后普通快进 `git ... push origin main`，绝不用 `--force`/`--force-with-lease`、不改写远端历史。
7. **推送失败**：不重复推两次、不 reset 别人的提交。保存错误与 `git status`，如实报告本地是否留有未推送提交。下一轮若开跑时本地领先或工作树脏，按第三节停下等待处理。

若第 1–4 步失败且开始时工作树干净：把失败草稿、审计/错误日志留在 `.cache/daily-hot/`，对受管文件执行 `git restore -- .` 回到 HEAD；检查 `git status --short`，仅移除本轮新生成且未跟踪的页面（如今天新路由目录与新增标签页），绝不清 `.cache`、`recovered` 或用户文件。确认工作树恢复干净、日志写明阶段与错误后停止，不提交不推送。

## 七、线上核对与留痕

推送后用 `git ls-remote origin refs/heads/main` 或 GitHub API 核对远端 `main` 等于本地完整提交哈希。随后对以下公开地址做 GET，并带无缓存查询参数或 `Cache-Control: no-cache`，GitHub Pages 构建可能延迟，可每 15–30 秒重试，最多约 10 分钟：

- 新文章规范 URL（`https://phoenixlucky.github.io` + 目录中该文的 `link`）：HTTP 200，页面含唯一文章标题与编辑说明；
- `https://phoenixlucky.github.io/`：首页出现该文卡片和链接；
- `https://phoenixlucky.github.io/content.json`：`posts` 含该文标题与链接，数量等于文章总数；
- `https://phoenixlucky.github.io/search-index.json`：含该文条目，数量为文章总数 + 5；
- 抽一个新建的年度/月度归档页（如有），确认可访问。若线上仍是旧缓存，记录最后观察时间、HTTP 状态与实际表现；不要为催刷新重复提交空改动。

把 `result.json` 写入运行目录：`run_date`、`status`（`published_live` / `pushed_pending` / `skipped` / `failed`）、`stage`、`title`、`url`、`commit`、`origin_main`、`counts`、`new_article_warnings`、`live_checks`、`trend_evidence`、`sources`、`error`。Web 检索或选题阶段失败也要写 `skipped` 日志；本地生成/校验失败写 `failed`。日志不含 token、Cookie、隐私原文。成功发布后可把这次的日期、标题、URL、摘要与校验证据简记到本地 `MEMORY.md`；不要把整篇正文或冗长命令输出倒进记忆。

## 八、给定时运行的最终答复

结尾必须给用户一份简短中文值班回执，而不是空泛承诺：

- 成功：运行时间；状态「已发布并线上验证」或「已推送，线上待刷新」；标题、主题与相关度、1–2 条热度证据；文章 URL；实际打开并核对的来源及数量；生成/审计统计（硬错 0、新稿 warnings 0）；提交短哈希与远端/线上检查结果。
- 跳过或失败：运行时间；「未发布」；停在哪一阶段；可核实的失败原因；保留的草稿/日志位置；下一轮自动可恢复的条件或需要人工处理的具体动作。绝不把失败写成上线。

## 九、运维边界

- DSH 内置自动化由本机桌面宿主投递，宿主须在发生时点运行；投递只表示指令进入会话，不代表执行成功。宿主重启后，重复任务只发送最近一次错过的发生时点，不逐日补齐更早场次；因此实际开跑可能晚于 21:00，仍按第三节取当时北京时间、查重、检查工作树，每次运行最多发一篇，不擅自补写多篇。断网或模型不可用时宁可不发并留痕，恢复后先查上次状态，不重复发布。
- 暂停、恢复、修改时间用 DSH「自动化任务」界面；修改流程先改本手册，并保持最终提示词指向本路径。停用调度不会删除 `state.json`、`daily_articles.json` 或已发布文章。
- 自动化直接发布到公开站点是用户的明确授权；不能借授权扩大范围做与本站无关的营销、交易喊单、攻击性内容或泄露隐私。方向发生冲突时以用户当前要求为准并报告。
