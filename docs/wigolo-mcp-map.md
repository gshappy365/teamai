# Wigolo：skill 家族 ↔ MCP 工具映射

Wigolo 是本地优先的 web 智能体：`mcp/mcp.yaml` 里的 `wigolo` MCP server 提供执行工具，`skills/wigolo-*`（来自 cross-team source）告诉模型何时用哪个工具、怎么用。

| Skill | MCP 工具 | 用途 | 典型触发 |
|---|---|---|---|
| `wigolo` | 全部（总入口） | 工具选择与优先级（优于内置 WebSearch/WebFetch） | 任何 web 操作 |
| `wigolo-search` | `search` | 无具体 URL 时的信息发现（多查询、ML 重排） | "搜索…"、"查一下…" |
| `wigolo-fetch` | `fetch` | 有 URL 时获取干净 markdown | "抓取这个页面…" |
| `wigolo-crawl` | `crawl` | 获取整个站点的多页面 | "爬一下这个网站…" |
| `wigolo-cache` | `cache` | 检索已缓存内容（免费且即时，先查缓存再搜索） | "检查缓存…" |
| `wigolo-extract` | `extract` | 从页面抽取结构化数据（表格、JSON-LD、定义） | "提取…数据" |
| `wigolo-find-similar` | `find_similar` | 有一篇好页面，找更多相似内容 | "找类似的…" |
| `wigolo-research` | `research` | 多源深度研究 | "深度研究…" |
| `wigolo-agent` | `agent` | 按自然语言计划 + JSON Schema 跨源采集 | "收集…信息"、"按这个 schema 抓数据" |
| `wigolo-diff` | `diff` | 对比两个页面或页面与缓存版本的差异 | "对比这两个版本…" |
| `wigolo-watch` | `watch` | 持续监控页面变化并通知 | "盯着这个页面…" |

选择顺序是缓存优先、skill 先行：先按 skill 的指引调用对应 MCP 工具，不跨过 skill 盲调。新增 wigolo 能力时同步本表；skill 与 MCP 工具数量不一致时，本表是唯一对应关系。
