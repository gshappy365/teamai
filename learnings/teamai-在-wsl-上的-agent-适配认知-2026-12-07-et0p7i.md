---
title: "teamai 在 WSL 上的 agent 适配认知"
author: gshappy365
date: 2026-12-07
tags: [teamai, wsl, config, tool-usage]
related:
  REFERENCES: []
session: { platform: cursor, sessionId: a4728e49-a486-42af-9bb6-43ead1e6ceca }
---

## Context

在 WSL2 Ubuntu 上询问 teamai「适配了哪些 agent」。容易误以为存在单独的 WSL agent 白名单，或把 Windows 宿主上的 hook/shell 行为当成 WSL 内行为。

## Solution

- teamai **没有**专门的 WSL agent 列表；WSL 内 `process.platform` 为 `linux`，走普通 Linux 投递路径。
- Windows 宿主侧才有 Git Bash / 裸 `bash`（可能落到 WSL 启动器）的 hook 特殊分支；WSL 会话本身直接用 `bash`。
- 以本机 `teamai doctor` 实测为准：skills / rules / instructions / agents 投递通过的是 **claude、codex、cursor、pi、dsh、agy**；hooks 覆盖 claude、codex、cursor、pi、Antigravity。
- 内置 `TOOLS` 表还有更多 agent（copilot、kiro、trae、opencode 等），未安装则 doctor 不会给出结果。

## Lessons

- 问「WSL 适配了谁」时，回答应以本机 `teamai doctor` 通过项为准，而不是臆造 WSL 专用名单。
- 区分 Windows 宿主 hook 路径与 WSL 内 Linux 路径，避免把宿主调试经验套进发行版会话。
- Cursor 规则目录与 dsh 沙箱写入范围仍受工作区路径限制，与是否在 WSL 无关。
