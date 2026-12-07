---
title: "Skills123 外部教程接入选型：专题知识库而非技能包"
author: gshappy365
date: 2026-12-07
tags: [skills123, workflow, pattern, best-practice]
related:
  REFERENCES: []
session: { platform: cursor, sessionId: a4728e49-a486-42af-9bb6-43ead1e6ceca }
---

## Context

评估将 Datawhale Hello-Agents（https://hello-agents.datawhale.cc/，上游 datawhalechina/hello-agents）接入 Skills123。内容是系统性多智能体开源教程，不是可安装 Skill/插件目录。需要在「技能包 / 专题知识库 / 工作台架构」之间选型，并对照 `aihero-handbook`、`craft-anything` 的静态快照流程。

## Solution

- 收录形态定为**专题知识库**，稳定 id：`hello-agents-handbook`，label：`整理与归档`（外部既有教程快照，对齐 aihero；不是 Skills123 自写工具入门）。
- 不建技能包：无安装命令与技能条目边界。
- 工作台挂到 **Personal Agent 层**新建节点 `hello-agents`，用 `siteRefs` 引用专题。
- 许可为 **CC BY-NC-SA 4.0**：署名、非商业、相同方式共享；钉死上游 commit；禁止把 docsify SPA 壳直接挂站，必须生成真实静态 HTML。
- 落地拆成可验证的三 PR：快照生成器 → guides/首页/测试接线 → workbench 挂载。方案落在 `docs/research/hello-agents-inclusion-plan.md`。

## Lessons

- 连读开源教程默认进专题知识库；只有可安装的 Skill/插件才进技能包。
- `整理与归档` 用于外部教程全文快照；`入门与实践` 用于本站自写的工具入门。
- 许可与快照边界（排除 `code/`、英文平行稿、Extra 章）应先写入 `docs/research/` 再动手。
- ADR 0001 要求真实静态路由；上游若是 SPA，必须先静态化再发布。
