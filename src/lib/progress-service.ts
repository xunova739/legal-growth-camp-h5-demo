// 本地进度服务 - 按年龄段隔离的进度存储
// 所有进度数据按 ageGroup 分隔，避免不同年龄段数据互相覆盖

import type { AgeGroup } from "./content-types";

// ==================== 存储键 ====================

const PROGRESS_KEY = "fzcyy.progress.v2";
const PROFILE_KEY = "fzcyy.profile.v1"; // 旧版 profile 键，用于迁移
const RESET_MARKER_KEY = "fzcyy.reset.marker.v1"; // 阻止 migration replay

const VALID_AGE_GROUPS: AgeGroup[] = ["primary", "junior", "senior", "college"];

function isAgeGroup(value: unknown): value is AgeGroup {
  return VALID_AGE_GROUPS.includes(value as AgeGroup);
}

function normalizeAge(value: unknown): AgeGroup {
  return isAgeGroup(value) ? value : "primary";
}

// ==================== 类型定义 ====================

/** 单次答题记录 */
export type AnswerRecord = {
  questionId: string;
  selectedAnswer: "A" | "B" | "C" | "D" | null; // null 表示未作答
  isCorrect: boolean;
  earnedPoints: number;
};

/** 单次小测尝试记录 */
export type QuizAttempt = {
  attemptId: string;
  courseId: string;
  ageGroup: AgeGroup;
  startedAt: string;
  submittedAt: string;
  elapsedSeconds: number;
  totalQuestions: number;
  correctCount: number;
  quizStreak: number; // 本次答题连续答对数
  answers: AnswerRecord[];
  earnedPoints: number;
  earnedBadgeIds: string[];
  reviewQuestionIds: string[];
};

/** 课程进度 */
export type CourseProgress = {
  courseId: string;
  status: "not_started" | "in_progress" | "completed";
  startedAt?: string;
  completedAt?: string;
  lastAccessedAt?: string;
  progressPercent: number;
};

/** 年龄段进度数据 */
export type AgeGroupProgress = {
  selectedAge: AgeGroup;
  points: number;
  streak: number;
  studiedDays: number;
  lastStudyDate?: string;
  courseProgress: Record<string, CourseProgress>;
  quizAttempts: Record<string, QuizAttempt[]>;
  favorites: string[];
  earnedBadgeIds: string[];
  unlockedOutfitIds: string[];
  certProgress: number;
};

/** 全局进度存储结构 */
export type ProgressStore = {
  version: 2;
  currentAgeGroup: AgeGroup;
  ageGroups: Record<AgeGroup, AgeGroupProgress>;
  createdAt: string;
  updatedAt: string;
};

// ==================== 默认值 ====================

/** 创建全新的年龄段进度数据（深隔离，每个 ageGroup 独立） */
function createDefaultAgeGroupProgress(age: AgeGroup): AgeGroupProgress {
  return {
    selectedAge: age,
    points: 0,
    streak: 0,
    studiedDays: 0,
    courseProgress: {}, // 独立空对象
    quizAttempts: {}, // 独立空对象
    favorites: [], // 独立空数组
    earnedBadgeIds: [], // 独立空数组
    unlockedOutfitIds: [], // 独立空数组
    certProgress: 0,
  };
}

/** 创建全新的进度存储（深隔离，每个 ageGroup 独立初始化） */
function createDefaultProgressStore(): ProgressStore {
  return {
    version: 2,
    currentAgeGroup: "primary",
    ageGroups: {
      primary: createDefaultAgeGroupProgress("primary"),
      junior: createDefaultAgeGroupProgress("junior"),
      senior: createDefaultAgeGroupProgress("senior"),
      college: createDefaultAgeGroupProgress("college"),
    },
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  };
}

// ==================== 内部辅助函数 ====================

function getStore(): ProgressStore | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(PROGRESS_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as ProgressStore;
  } catch {
    return null;
  }
}

function saveStore(store: ProgressStore): void {
  if (typeof window === "undefined") return;
  store.updatedAt = new Date().toISOString();
  localStorage.setItem(PROGRESS_KEY, JSON.stringify(store));
}

function ensureAgeGroupProgress(store: ProgressStore, age: AgeGroup): AgeGroupProgress {
  if (!store.ageGroups[age]) {
    store.ageGroups[age] = createDefaultAgeGroupProgress(age);
  }
  return store.ageGroups[age];
}

function normalizeStore(store: ProgressStore): ProgressStore {
  store.currentAgeGroup = normalizeAge(store.currentAgeGroup);
  for (const age of VALID_AGE_GROUPS) {
    ensureAgeGroupProgress(store, age);
  }
  return store;
}

function getOrCreateStore(): ProgressStore {
  const existing = getStore();
  if (existing) {
    return normalizeStore(existing);
  }

  const newStore = createDefaultProgressStore();
  migrateFromOldProfile(newStore);
  saveStore(newStore);
  return newStore;
}

/** 从旧版 profile 数据迁移（仅在无 reset marker 时执行） */
function migrateFromOldProfile(store: ProgressStore): void {
  if (typeof window === "undefined") return;

  // 如果存在 reset marker，跳过迁移，防止数据复活
  if (localStorage.getItem(RESET_MARKER_KEY)) {
    return;
  }

  try {
    const oldRaw = localStorage.getItem(PROFILE_KEY);
    if (!oldRaw) return;

    const oldProfile = JSON.parse(oldRaw);
    if (oldProfile && oldProfile.age) {
      // 检测并警告未知字段，避免静默丢失数据
      const knownFields = [
        "nickname",
        "age",
        "level",
        "points",
        "streak",
        "studied",
        "badges",
        "certProgress",
      ];
      const unknownFields = Object.keys(oldProfile).filter((k) => !knownFields.includes(k));
      if (unknownFields.length > 0) {
        console.warn("progress-service: un-migrated profile fields:", unknownFields);
      }

      // 验证 age 值是否为合法 AgeGroup，防止 invalid age crash
      if (!isAgeGroup(oldProfile.age)) {
        console.warn(
          "progress-service: invalid age value in old profile:",
          oldProfile.age,
          "defaulting to primary",
        );
        store.currentAgeGroup = "primary";
      } else {
        store.currentAgeGroup = oldProfile.age;
      }

      // 迁移基础数据到对应年龄段
      const ageProgress = store.ageGroups[store.currentAgeGroup];
      if (ageProgress) {
        ageProgress.points = oldProfile.points ?? 0;
        ageProgress.streak = oldProfile.streak ?? 0;
        ageProgress.studiedDays = oldProfile.studied ?? 0;
        ageProgress.certProgress = oldProfile.certProgress ?? 0;

        // 迁移已获得的徽章数量（假设前 N 个为已获得）
        const badgeCount = oldProfile.badges ?? 0;
        if (badgeCount > 0) {
          // 使用默认徽章列表的前 badgeCount 个
          const defaultBadgeIds = ["b1", "b2", "b3", "b4", "b5", "b6"];
          ageProgress.earnedBadgeIds = defaultBadgeIds.slice(0, badgeCount);
        }
      }
    }
  } catch {
    // 迁移失败不影响新存储使用
  }
}

// ==================== 公开 API ====================

/** 获取当前选中的年龄段 */
export function getCurrentAgeGroup(): AgeGroup {
  const store = getOrCreateStore();
  return normalizeAge(store.currentAgeGroup);
}

/** 设置当前选中的年龄段 */
export function setCurrentAgeGroup(age: AgeGroup): void {
  const store = getOrCreateStore();
  store.currentAgeGroup = age;
  saveStore(store);
}

/** 获取指定年龄段的进度数据（返回 deep copy 防止外部直接 mutate） */
export function getAgeGroupProgress(age: AgeGroup): AgeGroupProgress {
  const store = getOrCreateStore();
  const data = ensureAgeGroupProgress(store, age);
  // structuredClone 确保嵌套对象也完全隔离
  return structuredClone(data);
}

/** 获取当前年龄段的进度数据 */
export function getCurrentProgress(): AgeGroupProgress {
  return getAgeGroupProgress(getCurrentAgeGroup());
}

// ==================== 课程进度 ====================

/** 获取课程进度 */
export function getCourseProgress(courseId: string): CourseProgress | null {
  const progress = getCurrentProgress();
  return progress.courseProgress[courseId] ?? null;
}

/** 更新课程进度 */
export function updateCourseProgress(
  courseId: string,
  status: "not_started" | "in_progress" | "completed",
  progressPercent?: number,
  age?: AgeGroup,
): void {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  const ageProgress = ensureAgeGroupProgress(store, targetAge);

  const existing = ageProgress.courseProgress[courseId];
  const now = new Date().toISOString();

  ageProgress.courseProgress[courseId] = {
    courseId,
    status,
    startedAt: existing?.startedAt ?? (status !== "not_started" ? now : undefined),
    completedAt: status === "completed" ? now : existing?.completedAt,
    lastAccessedAt: now,
    progressPercent:
      progressPercent ?? (status === "completed" ? 100 : (existing?.progressPercent ?? 0)),
  };

  saveStore(store);
}

// ==================== 答题记录 ====================

/** 保存小测尝试记录 */
export function saveQuizAttempt(attempt: QuizAttempt): void {
  const store = getOrCreateStore();
  const ageProgress = ensureAgeGroupProgress(store, attempt.ageGroup);

  if (!ageProgress.quizAttempts[attempt.courseId]) {
    ageProgress.quizAttempts[attempt.courseId] = [];
  }

  if (
    ageProgress.quizAttempts[attempt.courseId].some((item) => item.attemptId === attempt.attemptId)
  ) {
    return;
  }

  ageProgress.quizAttempts[attempt.courseId].push(attempt);

  // 更新积分和徽章
  ageProgress.points += attempt.earnedPoints;
  for (const badgeId of attempt.earnedBadgeIds) {
    if (!ageProgress.earnedBadgeIds.includes(badgeId)) {
      ageProgress.earnedBadgeIds.push(badgeId);
    }
  }

  saveStore(store);
}

/** 获取课程的最新小测尝试 */
export function getLatestAttempt(courseId: string, age?: AgeGroup): QuizAttempt | null {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  const ageProgress = ensureAgeGroupProgress(store, targetAge);

  const attempts = ageProgress.quizAttempts[courseId];
  if (!attempts || attempts.length === 0) return null;

  return attempts[attempts.length - 1];
}

/** 获取课程的所有小测尝试 */
export function getAllAttempts(courseId: string, age?: AgeGroup): QuizAttempt[] {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  const ageProgress = ensureAgeGroupProgress(store, targetAge);

  return ageProgress.quizAttempts[courseId] ?? [];
}

// ==================== 收藏 ====================

/** 切换题目收藏状态 */
export function toggleQuestionFavorite(questionId: string): boolean {
  const store = getOrCreateStore();
  const ageProgress = ensureAgeGroupProgress(store, store.currentAgeGroup);

  const index = ageProgress.favorites.indexOf(questionId);
  if (index >= 0) {
    ageProgress.favorites.splice(index, 1);
    saveStore(store);
    return false;
  } else {
    ageProgress.favorites.push(questionId);
    saveStore(store);
    return true;
  }
}

/** 检查题目是否已收藏 */
export function isQuestionFavorite(questionId: string): boolean {
  const progress = getCurrentProgress();
  return progress.favorites.includes(questionId);
}

/** 获取所有收藏的题目 ID */
export function getFavorites(): string[] {
  return getCurrentProgress().favorites;
}

// ==================== 勋章与装扮 ====================

/** 获取已获得的勋章 ID 列表 */
export function getEarnedBadges(age?: AgeGroup): string[] {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).earnedBadgeIds;
}

/** 获取已解锁的装扮 ID 列表 */
export function getUnlockedOutfits(age?: AgeGroup): string[] {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).unlockedOutfitIds;
}

/** 授予奖励（积分、勋章、装扮） */
export function awardRewards(
  points: number,
  badgeIds?: string[],
  outfitIds?: string[],
  age?: AgeGroup,
): void {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  const ageProgress = ensureAgeGroupProgress(store, targetAge);

  ageProgress.points += points;

  if (badgeIds) {
    for (const badgeId of badgeIds) {
      if (!ageProgress.earnedBadgeIds.includes(badgeId)) {
        ageProgress.earnedBadgeIds.push(badgeId);
      }
    }
  }

  if (outfitIds) {
    for (const outfitId of outfitIds) {
      if (!ageProgress.unlockedOutfitIds.includes(outfitId)) {
        ageProgress.unlockedOutfitIds.push(outfitId);
      }
    }
  }

  saveStore(store);
}

// ==================== 学习统计 ====================

/** 获取当前积分 */
export function getPoints(age?: AgeGroup): number {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).points;
}

/** 获取当前连续学习天数 */
export function getStreak(age?: AgeGroup): number {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).streak;
}

/** 获取累计学习天数 */
export function getStudiedDays(age?: AgeGroup): number {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).studiedDays;
}

/** 获取证书进度 */
export function getCertProgress(age?: AgeGroup): number {
  const store = getOrCreateStore();
  const targetAge = age ?? store.currentAgeGroup;
  return ensureAgeGroupProgress(store, targetAge).certProgress;
}

/** 记录学习天数（用于更新 streak） */
export function recordStudyDay(): void {
  const store = getOrCreateStore();
  const ageProgress = ensureAgeGroupProgress(store, store.currentAgeGroup);
  const today = new Date().toISOString().split("T")[0];

  if (ageProgress.lastStudyDate !== today) {
    ageProgress.studiedDays += 1;

    // 更新连续学习天数
    const yesterday = new Date(Date.now() - 86400000).toISOString().split("T")[0];
    if (ageProgress.lastStudyDate === yesterday) {
      ageProgress.streak += 1;
    } else {
      ageProgress.streak = 1;
    }

    ageProgress.lastStudyDate = today;
    saveStore(store);
  }
}

// ==================== 数据重置 ====================

/** 重置所有演示数据（仅清除进度，保留用户 profile） */
export function resetDemoData(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(PROGRESS_KEY);
  // 写入 reset marker，阻止后续 migration 从旧 profile replay 进度数据
  localStorage.setItem(RESET_MARKER_KEY, "true");
  // 注意：不删除 PROFILE_KEY (fzcyy.profile.v1)，保留用户昵称和等级
}

/** 重置指定年龄段的数据 */
export function resetAgeGroupData(age: AgeGroup): void {
  const store = getOrCreateStore();
  store.ageGroups[age] = createDefaultAgeGroupProgress(age);
  saveStore(store);
}

// ==================== 导出辅助类型 ====================

/** 生成唯一的尝试 ID */
export function generateAttemptId(): string {
  return `attempt-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}
