# 法治成长营 H5 Demo 一期验收交付文档

## 1. 快速启动

### 1.1 安装依赖

```bash
bun install
# 或
npm install
```

### 1.2 开发服务器

```bash
bun run dev
# 或
npm run dev
```

访问 http://localhost:5173 （端口可能不同，查看终端输出）

### 1.3 构建

```bash
bun run build
# 或
npm run build
```

### 1.4 预览构建产物

```bash
bun run preview
# 或
npm run preview
```

---

## 2. 一期包含范围

### 2.1 核心功能

| 功能 | 路由 | 状态 |
|------|------|------|
| 年龄段选择 | `/welcome` | ✅ 已实现 |
| 五项底部导航 | TabBar 组件 | ✅ 已实现 |
| 首页 | `/home` | ✅ 已实现 |
| 学习页 | `/study` | ✅ 已实现 |
| 课程详情 | `/study/$courseId` | ✅ 已实现 |
| 小测开始页 | `/quiz/$courseId/intro` | ✅ 已实现 |
| 答题页 | `/quiz/$courseId` | ✅ 已实现 |
| 结果页 | `/quiz/$courseId/result` | ✅ 已实现 |
| 挑战页 | `/challenge` | ✅ 已实现 |
| 成长页 | `/growth` | ✅ 已实现 |
| 装扮入口 | `/outfit` | ✅ 已实现 |
| 我的页 | `/profile` | ✅ 已实现 |

### 2.2 数据层

- **Mock 数据**: `src/lib/mock-data.ts`
  - 4 个年龄段（小学/初中/高中/大学）
  - 8 个主题（每年龄段 2 个）
  - 每主题至少 1 课程、3 题目
  - 勋章、装扮配置

- **内容服务**: `src/lib/content-service.ts`
  - getAgeSegments, getThemesByAge, getCoursesByAge
  - getCourseById, getQuestionsByCourseId
  - getBadges, getOutfits

- **进度服务**: `src/lib/progress-service.ts`
  - localStorage 按年龄段隔离存储
  - 答题记录、积分、勋章、装扮解锁
  - `resetDemoData()` 重置函数

### 2.3 年龄段支持

| ID | 名称 |
|------|------|
| `primary` | 小学生 |
| `junior` | 初中生 |
| `senior` | 高中生 |
| `college` | 大学生 |

---

## 3. 一期不包含范围

以下功能在一期 Demo 中**未实现**，仅作为占位或二期规划：

| 排除项 | 说明 |
|------|------|
| 真实后端 API | 无服务端，全部 mock 数据 |
| 微信授权登录 | 无 OAuth，本地选择年龄段 |
| App 构建 | 仅 H5，无 iOS/Android 包 |
| 家长角色 | 无家长入口，无家长端 |
| 老师后台 | 仅学生端，老师入口显示"即将上线" |
| 学校权限 | 无学校/班级管理 |
| AI 生图 API | 无自动生成图片，使用占位图 |
| 角色移动 | 无摇杆、跳跃、冲刺、地图探索 |
| 寻宝玩法 | `/challenge` 中仅"二期敬请期待" Banner |

---

## 4. 黄金路径验收清单

从空 localStorage 到完成答题并查看结果：

### 步骤 1: 清空数据

打开浏览器开发者工具 → Application → Local Storage → 删除所有 `fzcyy.*` 键

或在代码中调用：
```javascript
localStorage.removeItem('fzcyy.progress.v2');
localStorage.removeItem('fzcyy.profile.v1');
```

### 步骤 2: 进入欢迎页

1. 访问 `/welcome`
2. 确认显示四个年龄段卡片：小学生、初中生、高中生、大学生
3. 确认显示老师入口"即将上线"占位
4. 确认**无家长入口**

### 步骤 3: 选择年龄段

1. 点击任一年龄段（如"初中生"）
2. 输入昵称（可选）
3. 点击确认
4. 自动跳转到 `/home`

### 步骤 4: 验证首页

1. `/home` 显示当前年龄段（初中生）
2. 推荐课程为初中生专属内容
3. 底部 TabBar 显示五个入口：首页、学习、挑战、成长、我的

### 歲骤 5: 进入学习页

1. 点击"学习" Tab
2. 仅显示初中生主题和课程
3. 课程卡片显示进度、状态

### 步骤 6: 进入课程详情

1. 点击任一课程卡片
2. 显示学习目标、情景导入、知识讲解、法律小贴士
3. 点击"开始小测"

### 步骤 7: 小测开始页

1. 显示题目数量、预计用时、奖励说明
2. 点击"开始答题"

### 步骤 8: 答题

1. 显示题干、四个选项
2. 选择一个选项
3. 显示正确/错误状态、解析、风险提醒、法律小贴士
4. 点击下一题继续

### 步骤 9: 交卷结果

1. 答完所有题目后点击交卷
2. 显示正确率、用时、获得积分、徽章进度
3. 显示待复习题目数量

### 歲骤 10: 验证成长页

1. 点击"成长" Tab
2. 确认积分、徽章数量更新
3. 点击"我的装扮"入口

### 步骤 11: 验证装扮页

1. `/outfit` 显示蓝小秦、粉小漫装扮列表
2. 已解锁装扮显示"已解锁"标签
3. 未解锁装扮显示解锁条件

### 歲骤 12: 验证我的页

1. 点击"我的" Tab
2. 确认显示年龄段、积分、学习天数
3. 确认**无家长入口**

### 歲骤 13: 切换年龄段

1. 在"我的"页点击设置
2. 切换到"高中生"
3. 返回"学习"页，确认显示高中生课程
4. 切回"初中生"，之前答题进度保留

---

## 5. 重置演示数据

### 方法 1: 浏览器开发者工具

1. 打开 DevTools → Application → Local Storage
2. 删除以下键：
   - `fzcyy.progress.v2`
   - `fzcyy.profile.v1`

### 方法 2: 页面调用

在任意页面控制台执行：

```javascript
// 完全重置
localStorage.removeItem('fzcyy.progress.v2');
localStorage.removeItem('fzcyy.profile.v1');
location.reload();
```

### 方法 3: 代码函数

项目已实现 `resetDemoData()` 函数：

```typescript
import { resetDemoData } from '@/lib/progress-service';

// 重置所有演示数据
resetDemoData();
```

---

## 6. 技术栈

| 层级 | 技术 |
|------|------|
| 框架 | TanStack Router + React 19 |
| 构建 | Vite 7 |
| 样式 | Tailwind CSS 4 |
| UI 组件 | Radix UI |
| 数据 | 本地 Mock + localStorage |
| 包管理 | Bun (推荐) / npm |

---

## 7. 文件结构

```
src/
├── components/
│   └── TabBar.tsx          # 五项底部导航
├── lib/
│   ├── content-types.ts    # 类型定义
│   ├── content-service.ts  # 内容适配层
│   ├── mock-data.ts        # Mock 数据
│   └── progress-service.ts # 进度存储
├── routes/
│   ├── welcome.tsx         # 年龄选择
│   ├── home.tsx            # 首页
│   ├── study.tsx           # 学习列表
│   ├── study.$courseId.tsx # 课程详情
│   ├── quiz.$courseId.intro.tsx  # 小测开始页
│   ├── quiz.$courseId.tsx  # 答题页
│   ├── quiz.$courseId.result.tsx # 结果页
│   ├── challenge.tsx       # 挑战页
│   ├── growth.tsx          # 成长页
│   ├── outfit.tsx          # 装扮页
│   └── profile.tsx         # 我的页
```

---

## 8. 验收命令

```bash
# 安装依赖
bun install

# TypeScript 检查
npx tsc --noEmit

# 构建（依赖完整时）
bun run build

# 开发服务器
bun run dev
```

---

## 9. 已知限制

1. **Node.js v24 + macOS 签名冲突**: Node.js v24 对 native 模块有更严格的 Team ID 检查，可能导致 lightningcss、rollup native 模块加载失败。推荐使用 Node.js v22 或更早版本
2. **构建依赖**: lightningcss/rollup native 模块在某些环境可能缺失，需完整安装 node_modules
3. **解决方案**:
   - 使用 Node.js v22 LTS
   - 或使用 bun（支持 WASM rollup fallback）
   - 或设置环境变量 `NODE_OPTIONS="--no-experimental-require-module"`
4. **浏览器自动化**: macOS Team ID 签名问题可能影响 Playwright 自动化验证
5. **图片占位**: 无真实图片，使用 imagePrompt 文本占位
6. **IP 资产**: 蓝小秦、粉小漫使用 placeholder 图片

---

## 10. 二期规划参考

详见 `docs/product/phase-2-mvp-prd.md`