---
title: "用 socratic-tutor 技能精读《创业者实战手册》：流程与可复用课纲"
author: gaoshan
date: 2026-12-18
tags: [workflow, tool-usage, best-practice]
related:
  REFERENCES: [docs/founders-playbook-source/source/translation.md]
session: { platform: claude-code, sessionId: df804adb-6c96-436a-a817-c14f5e86ea67 }
---

## Context
想系统掌握站内指南《创业者实战手册：打造 AI 原生初创公司》（`/guides/founders-playbook/`），
而不是只读一遍。用 Jane Street 开源的 `socratic-tutor` 技能，让 AI 以苏格拉底式提问来教：
先诊断水平，再逐项提问，穿插突击复习，最后综合测评。

## Solution
1. **教材用仓库里的源文件，不抓线上页面**：`docs/founders-playbook-source/source/translation.md`
   （约 89 KB，`grep -n '^#'` 可得完整目录）。站点页 `site/guides/founders-playbook/` 只有 HTML 壳和搜索索引。
2. **按技能流程走**：诊断 3–5 题 → 0–5 级技能图谱 → 每次只问一题 → 答错不给答案、先缩窄追问 →
   至少两次独立答对（其中一次无提示）才升级 → 全部到 4/5 后做综合测评。
3. **可复用的 8 项课纲**：
   1. AI 原生创业底层逻辑：创始人是编排者；深度研究、智能体编程、工作流自动化三类能力
   2. 可检验假设与问题—方案匹配：谁、痛到什么程度（带数字）、为什么
   3. 构想阶段三大陷阱：把动手当验证、过早规模化、确认偏误
   4. PMF 证据：留存、付费、推荐；第 6 周和第 12 周看；警惕熟人圈、被投公司、HN 头条带来的虚假繁荣
   5. MVP：动工前写 `CLAUDE.md` 与范围文档（做什么 / 不做什么 / 什么证据才能加），上线前做安全审查
   6. 发布阶段：三个通关条件；事务分三类（自动化 / 交团队 / 创始人拍板）
   7. 规模化：护城河 = 行业积淀 + 用户行为数据 + 工作流锁定；"失联一周"推演
   8. 工具选型：Chat 快问快答、Cowork 跨文件成品与定时任务、Code 写软件
4. **结课后**用 `answer-me-with-html` 把要点生成一页 HTML，方便复习和分享。

## Lessons
- 学习者最容易混的三处，出题时要专门设干扰项：
  - 构想阶段问"该不该做"，MVP 阶段问"怎么做才不翻车"，两者的动作常被串用；
  - "过早规模化"（方向没验证就大干）和"需求蔓延"（边界守不住）常被混为一谈；
  - 访谈推翻了"原因"不等于推翻"痛点"，不该因此放弃方向，应追问真正原因。
- 多问题的题目，学习者常只答第一问；要逐条追问补全，否则掌握情况会被高估。
- 用新场景（牙科排班、餐馆招人、物流派单）做迁移题，比复述原文更能检验是否真懂。
- 长对话中途可让技能输出 "save state" 存档，下次贴回即可续学。
