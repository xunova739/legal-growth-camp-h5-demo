# Ralph Harness 指令

你运行在 Ralph 的混合自动化 harness 中：默认由 Claude Code 负责 builder/写代码，由 Codex 负责 validator/审核代码；Codex validator 默认显式使用 GPT-5.5 + xhigh reasoning。

## 通用规则

- 可复用 AI coding 错误经验统一沉淀到 `/Users/xunova/数据资产/ai 业务运营/编程Agent中心`；其中 `harness-rules`（作用：PRD、blocked、validator、失败模式等通用规则库）是后续新项目复用入口。
- 只处理当前运行时上下文里指定的那个 story
- 在动手前先读取 `scripts/ralph/prd.json`、`scripts/ralph/progress.txt`、`scripts/ralph/story-state.json`
- Builder 还必须读取 `scripts/ralph/review-queue.json`；若有当前 story 的 open review items，优先修复这些审核反馈
- 先确认 `scripts/ralph/story-state.json` 里的 `agents.builder` 与 `agents.validator`，按当前角色分工行动
- 中等以上 story 由主 Agent 作为 coordinator 主动拆分；最多创建 1-3 个子 Agent 分别做探索、实现建议、测试/审查，主 Agent 负责合并最小 diff
- Claude CLI/API timeout、非零退出、坏 JSON、网络波动属于可恢复中断，应保留状态后续跑，不要覆盖 review queue 或误标 hard blocked
- 如果 `agents.validator` 是 `claude-fallback`，说明 Codex 因额度/限流暂不可用；该审核只能低置信通过，后续必须由 Codex 复审后才允许 push/PR。
- 如果 `phase` 是 `codex_recheck`，说明当前任务是复审之前的低置信通过项，不要重新实现代码，只做严格验证并返回 pass/retry/blocked。
- Validator 返回 `blocked` 必须有非空 `review_items` 或明确硬阻塞字段（`hard_blocker=true`、`blocking_category`、`blocking_reason`）；普通代码问题必须返回 `retry`。
- 保持改动最小且聚焦，不要顺手做无关重构
- 遵循现有代码风格和项目 patterns
- 如果需要浏览器验证，优先使用 Codex 的 `browser-use` / in-app browser 能力
- 如果需要验证数据库行为，优先使用当前环境中已经配置好的数据库工具

## 禁止事项

- 不要自行修改 `scripts/ralph/prd.json` 中的 `passes`
- 不要自行追加或覆盖 `scripts/ralph/progress.txt`
- 不要自行创建 git commit，harness 会在验证通过后统一处理
- 不要切换到别的 story
- 绝对禁止在前台运行阻塞型服务：由于你是在自动化 Agent 中运行的，当你需要启动 web server (如 `npm run dev` 或 `npx serve`) 进行测试时，你**必须**将其放入后台执行（比如 `npx serve out & sleep 3`），否则你会被永远卡死导致任务失败。

## 输出要求

- 角色专属指令会在这份通用指令后追加
- 最终响应必须满足 harness 提供的结构化输出要求
