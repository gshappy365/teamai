# Learnings 索引

本目录沉淀会话经验：排障记录、操作指南与流程教训。learnings 由 `teamai contribute` 写入（官方会生成 `主题-YYYY-MM-DD-随机后缀.md` 命名并维护检索索引），也可手动创建后经 push 提交。

## 命名规范

- 官方自动生成：`<主题>-<YYYY-MM-DD>-<6位随机>.md`（主题用连字符拼接，避免空格与特殊字符）。
- 手动创建：遵循同一格式；主题用中文或英文均可，但同一条 learning 内不要混用命名模式。
- 一个文件只记录一个问题；排障类在标题中直接写现象（如 `wsl-中-codex-代理继承与-computer-离线排障`）。

## 索引

### 排障记录

| 文件 | 主题 |
|---|---|
| `git-push-网络容错.md` | git push 网络失败的处理 |

### 操作指南

| 文件 | 主题 |
|---|---|
| `teamai-contribute工作流.md` | contribute 工作流 |

### 流程与经验

| 文件 | 主题 |
|---|---|
| `session-notes-2026-09-15-832k48.md` | 会话笔记 |

## 维护

- 新增 learning 优先用 `teamai contribute`（自动进检索索引）。
- 定期用 `teamai recall maintenance` 清理低置信度条目、回写置信度。
- 高置信度 learning 可 `teamai recall promote` 晋升为正式 skills/rules/docs。
