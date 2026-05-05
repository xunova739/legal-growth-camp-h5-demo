# Ralph 执行经验沉淀

## 文档定位

本文从 `scripts/ralph/progress.txt`、`review-queue.json`、`review-queues.json` 和 `story-state.json` 中提炼可复用经验。

原始 builder / validator / review aggregation JSON、Playwright 页面快照、worker 日志属于运行产物，不适合长期放在业务仓库。它们的价值应沉淀为：

- 失败模式
- 审核规则
- 验证脚本或检查点
- 下一次 PRD / story 拆分规则

## 1. 运行产物保留策略

业务仓库应保留：

- `scripts/ralph/prd.json`：本次执行事实 PRD。
- `scripts/ralph/story-state.json`：当前 story 状态。
- `scripts/ralph/review-queue.json`：当前待处理审核队列。
- `scripts/ralph/review-queues.json`：历史 review item 汇总。
- `scripts/ralph/progress.txt`：本轮执行流水摘要。
- `docs/product/ralph-execution-lessons.md`：可复用经验沉淀。

业务仓库不应保留：

- `builder-result*.json`
- `validator-result*.json`
- `review-aggregation*.json`
- `review-results.json`
- `agent-jobs.json`
- `async-review-deliveries.json`
- `ralph-worker.log`
- `.playwright-mcp/`
- `.codex/plugins/`

原因：这些文件体积大、重复、路径和时间戳强绑定，无法直接指导下一次开发。保留摘要和规则即可。

## 2. Ralph / Codex 审核流程经验

1. 异步 Codex 审核失败、超时、rate limit 或 channel 格式异常，不应直接判定 story 硬阻塞。
   正确处理：标记为 deferred / retry，保留 review item，等待可用审核或 fallback 复核。

2. Claude fallback 的 `low confidence / pending Codex recheck` 不能直接等同于通过。
   正确处理：只有通过当前代码审查、typecheck、focused lint、必要的结构化脚本或浏览器验证后，才能把低置信结果 reconcile 为 resolved。

3. `placeholder blocked` 是低信号阻塞，不应终结项目。
   正确处理：如果 blocked 没有具体文件、证据、修复方向和验收检查，应退回 `needs_recheck` 或 `retry`。

4. Review aggregator 可能丢失 fallback findings。
   正确处理：聚合器输出为空或低信号时，要保守保留 validator items，而不是清空队列。

5. 当 story-level commit 被跳过或 hash 指向初始提交时，validator 不能依赖 commit diff。
   正确处理：读取 runtime context、当前 worktree、PRD、story-state、review queue 后做 focused validation。

## 3. 本项目高频实现问题

### 3.1 Mock 数据合同

- 主题暴露给某年龄段时，必须保证该年龄段至少有对应课程和题目。
- 不要只看“有两个主题”，还要校验 `theme.ageGroups -> course.ageGroup -> QUESTIONS[courseId]` 的链路完整性。
- `rewardId` 必须和 `BADGES.id` 契约一致；如果一期只展示积分奖励，应显式允许 `rewardId: null` 并在 UI 中显示积分 fallback。
- `negativePrompt` 必须批量校验，统一包含真实照片、真实儿童、血腥、暴力、恐怖、品牌、成人化等禁止项。
- 学生端不能出现家长入口，但题目解释可以保留“老师、家人、可信任大人、警察”等求助对象。

### 3.2 localStorage / 进度服务

- 从 localStorage 读取的数据都是外部不可信输入，不能直接类型断言为 `AgeGroup`。
  应使用 `isAgeGroup(value): value is AgeGroup` 之类的守卫。

- 进度数据按年龄段隔离时，默认模板不能共享 nested object / array。
  应使用工厂函数或 deep clone 创建每个年龄段的独立默认值。

- 服务函数不应返回 store 内部对象的 live reference。
  对包含嵌套结构的数据，shallow copy 不够，需 `structuredClone` 或手动深拷贝。

- `resetDemoData()` 不应删除用户 profile。
  profile 包含昵称和等级，进度重置只应清理进度域。

- 保留 profile 的同时要防止 migration replay。
  本项目采用 reset marker：显式重置后不再从旧 profile 重新迁移积分、徽章、证书进度。

- 老数据迁移应记录未知字段警告，避免后续扩展字段静默丢失。

### 3.3 答题与奖励

- 交卷操作必须幂等，避免重复点击产生多条 attempt 或重复加分。
- 未答题不能伪造 `selectedAnswer: "A"`，应显式支持 null / undefined。
- 积分和徽章计算要明确 pre-save 与 post-save 的基准，避免 saveQuizAttempt 和 awardRewards 双重计分。
- attempt 中的 `earnedBadgeIds` 应代表本次交卷实际结果，不能只依赖题目上的 `rewardId`。
- 结果页读取 attempt 时应优先使用 courseId / course.ageGroup / stable attempt id，不应依赖全局 currentAgeGroup。

### 3.4 TanStack Router

- 文件路由应由 TanStack Router 生成，不手工改 `routeTree.gen.ts`。
- Quiz 前置页应使用 `quiz.$courseId.intro.tsx`，对应 `/quiz/$courseId/intro`。
- 二级页一般隐藏底部 TabBar，主一级页面保留五项导航。

### 3.5 UI 与视觉验收

- 一期视觉验收不能只看“页面能打开”，还要检查：
  - 五项底部导航。
  - 挑战 tab 中间突出。
  - 老师入口保留占位。
  - 无家长入口。
  - 蓝小秦 / 粉小漫位置合理。
  - 山海关、灯塔、海浪、贝壳等秦皇岛海岸元素有稳定露出。

- 图片占位应区分：
  - 有 `imagePrompt`：展示题目图片提示词占位。
  - 无 `imagePrompt`：展示生成中或无图占位。

## 4. 环境与验证经验

1. 本机多次出现 Node.js v24 与 Rollup / lightningcss 原生模块 macOS Team ID 签名冲突，导致 Vite dev server 或 build 失败。
   正确处理：
   - 优先用 Homebrew Node 或 Node 22 LTS 重新验证。
   - 不要把该类环境错误判定为业务代码失败。
   - 浏览器验证受阻时，必须补充结构化脚本、静态代码审查、typecheck、focused lint 作为替代证据。

2. `npm run lint` 可能被 `.codex/plugins/`、旧运行产物或无关文件拖垮。
   正确处理：
   - 清理 `.codex/plugins/` 和运行产物。
   - 对当前 story touched files 跑 focused ESLint / Prettier。
   - 最终交付前再跑全仓 lint。

3. Prettier 失败常常只是换行、对象 key、长行包裹问题。
   正确处理：先运行 `npx prettier --write <changed-files>`，避免因格式问题反复退回 builder。

## 5. 下次给 Ralph / GLM-5 的任务拆分建议

- 数据合同、Mock 数据、服务层、页面路由、视觉样式、持久化、验收文档应拆成独立 story。
- 每个数据填充 story 都要附带结构化检查要求，例如：
  - 每个暴露主题至少 1 门课程。
  - 每门课程至少 3 道题。
  - 每题 4 选项、1 答案、完整解释、风险提示、IP 话术和提示词字段。
- 每个本地持久化 story 都要包含：
  - 年龄段隔离测试。
  - reset 后不复活旧进度测试。
  - malformed localStorage 不崩溃测试。
  - 重复提交不重复计分测试。
- 每个 UI story 都要明确一级/二级页面关系和 TabBar 是否显示。

## 6. 清理结论

本轮清理删除的是原始运行噪声，不删除已沉淀的执行事实和经验。

长期保留路径：

- 项目交付信息：`docs/product/phase-1-demo-handoff.md`
- 二期计划：`docs/product/phase-2-mvp-prd.md`
- 用户流程审核：`docs/product/user-flow-audit.md`
- 内容填充规则：`docs/content/glm5-content-fill-guide.md`
- 视觉设计说明：`docs/design/phase-1-visual-design-brief.md`
- 本执行经验：`docs/product/ralph-execution-lessons.md`
