# Legal Growth Camp H5 Demo

法治成长营一期 H5 Demo。项目实现了分龄选择、首页、学习主题、课程详情、题卡答题、结果页、成长/勋章、装扮入口和挑战占位，并保留 Ralph 执行记录、一期交付说明、二期 MVP PRD、视觉设计说明和内容填充指南。

## Quick Start

```bash
npm install
npm run dev
```

本地访问：

```text
http://127.0.0.1:5173/welcome
```

如果在 Codex App 环境中遇到 `lightningcss` 原生模块签名问题，使用 Homebrew Node 路径启动：

```bash
PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin npm run dev -- --host 127.0.0.1 --port 5173
```

## Build

```bash
npm run build
```

同样建议在本机使用 Homebrew Node 路径构建：

```bash
PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin npm run build
```

## Key Documents

- `docs/product/phase-1-demo-handoff.md`: 一期验收交付说明
- `docs/product/phase-2-mvp-prd.md`: 二期 MVP 试点版 PRD
- `docs/product/user-flow-audit.md`: 用户流程与二级页面审计
- `docs/product/ralph-execution-lessons.md`: Ralph 执行产物提炼出的失败模式、审核经验和验证规则
- `docs/design/phase-1-visual-design-brief.md`: 一期视觉设计稿翻译与落地说明
- `docs/content/glm5-content-fill-guide.md`: 给 GLM 5 的内容填充指南
- `scripts/ralph/prd.json`: Ralph 执行 PRD
- `scripts/ralph/progress.txt`: Ralph 执行进度记录
- `scripts/ralph/review-queues.json`: 复审队列与关闭记录

原始 builder / validator / review aggregation JSON、Playwright 快照和 worker 日志属于运行产物，不放入长期仓库；可复用内容已提炼到 `docs/product/ralph-execution-lessons.md`。

## Scope

一期只做前端 Demo 和本地 Mock 数据，不接真实后台、不做微信登录、不做家长端、不做角色移动和寻宝小游戏。寻宝挑战、后台、真实数据库、学校/老师数据查看、素材审核流等放入二期/后续规划。
