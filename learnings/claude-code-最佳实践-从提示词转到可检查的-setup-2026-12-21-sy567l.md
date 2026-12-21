---
title: "Claude Code 最佳实践：从提示词转到可检查的 setup"
author: gshappy365
date: 2026-12-21
tags: [claude-code, best-practice, workflow, pattern, security]
related:
  REFERENCES:
    - rules/code-review-guide.md
    - docs/audit/README.md
    - docs/adr/0002-enforce-agent-facing-docs.md
session: { platform: cursor, sessionId: dc5e0de7-ce96-4d91-8a9d-0775d651051a }
---

## Context

阅读 Lydia Hallie 2026-12-16 的文章 [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/)。文章的判断是：模型已经能长时间自行推进，最佳实践从「把提示词写对」转到「把 setup 配好」。人不再逐步盯着 steering、approving、checking、orchestrating，这些职责改由模型、harness（deny / hook / sandbox / auto mode）和环境（CI、云会话、分支保护）接手。

本团队用 TeamAI 分发 skills、rules、docs 和 learnings。需要把这篇文章收成一条可检索经验：哪些内容该进每轮提示，哪些该进 skill / rule / hook / CI，以及 learning 在这条链上的位置。

## Solution

按文章的四段，把可执行结论落到本仓库已有机制：

1. **Steering：缩短常驻说明。** `CLAUDE.md` / 每轮注入的 rules 只保留代码里看不出来的事实，以及测试命令。目录导览、过期的 IMPORTANT/NEVER、为旧模型准备的逐步操作，应删掉或改成普通句子并写明原因。可重复流程放进 skill，调用时再读正文。本仓库 `docs/audit/` 已按同一原则压缩 always-on 文本。
2. **Approving 与 Saying no：硬规则交给 harness。** 模型「记得」一条 never/always 不等于强制。不可撤销的操作（读密钥、丢弃未提交改动、merge/publish/deploy）用 deny、hook 或 CI。能回滚的写错代码可以留给模型。
3. **Checking：完成标准必须能跑。** 先写验收测试，再改代码；用 `verify` 类 skill 真正跑项目；Stop hook 跑 `scripts/check.sh`，失败用 exit 2 把输出送回模型。每个 PR 跑同一套 CI。`REVIEW.md` 写清本仓库什么叫失败、证据要到文件和行、CI 已覆盖的不要再报、nit 设上限。写代码的会话不要审自己的 PR。
4. **Orchestrating：人只定目标和完成标准。** 长任务交给能跑检查的会话；合并仍取决于 CI、CODEOWNERS 和分支规则。云端 thread 不一定带上仓库里的 deny/hook，所以完成标准要写进项目说明，并由 CI 兜底。
5. **经验回流。** 文章建议每隔几周把重复出现的 review 意见和 revert 收成测试、lint 或 `REVIEW.md` 一行。TeamAI 对应路径是：会话结束 `teamai contribute` 写成 learning；合并 PR 用 `teamai import --from-mr`；成员 `teamai pull` 后靠 `teamai recall` 取回；多人采纳后再 `teamai recall promote` 升成 skill、rule 或 doc。

## Lessons

- 长会话的质量取决于 setup：常驻说明要短，步骤进 skill，硬约束进 deny/hook/CI，完成标准进可执行检查。
- Learning 记录「踩过什么坑、为什么这样配」；它默认不整篇注入上下文，靠 recall 按需取回。
- 反复出现的 review 问题不要只再写一条提示词，应升级为测试、lint、`REVIEW.md` 或 enforced rule。
- 换模型后重审旧说明：旧模型需要的 IMPORTANT 和逐步指令，可能让新模型用错范围。
- 外部长文先收成 learning，验证有用后再考虑晋升；不要把整篇博客复制进 always-on rules。
