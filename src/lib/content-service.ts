// 内容数据适配层
// 所有页面通过此模块获取内容，不直接读取 mock-data 原始数组
// 未来替换后端 API 时只需修改此文件

import {
  AGE_GROUPS,
  THEMES,
  COURSES,
  QUESTIONS,
  BADGES,
  OUTFITS,
  CHALLENGES,
  getCourseLessons,
  getCourseDuration,
  getCourseTag,
} from "./mock-data";
import type {
  AgeGroup,
  AgeGroupDisplay,
  Theme,
  Course,
  Question,
  Badge,
  Outfit,
  Challenge,
  QuizConfig,
} from "./content-types";

// 重导出辅助函数（适配层统一出口）
export { getCourseLessons, getCourseDuration, getCourseTag };

// ==================== 年龄段 ====================

/** 获取所有年龄段展示配置 */
export function getAgeSegments(): AgeGroupDisplay[] {
  return AGE_GROUPS;
}

// ==================== 主题 ====================

/** 获取指定年龄段的主题列表 */
export function getThemesByAge(age: AgeGroup): Theme[] {
  return THEMES.filter((t) => t.ageGroups.includes(age));
}

// ==================== 课程 ====================

/** 获取所有课程（用于首页推荐、学习列表等场景） */
export function getAllCourses(): Course[] {
  return COURSES;
}

/** 获取指定年龄段的课程列表 */
export function getCoursesByAge(age: AgeGroup): Course[] {
  return COURSES.filter((c) => c.ageGroup === age);
}

/** 根据 ID 获取课程，不存在返回 null */
export function getCourseById(id: string): Course | null {
  return COURSES.find((c) => c.id === id) ?? null;
}

// ==================== 题目 ====================

/** 根据课程 ID 获取题目列表，不存在返回空数组 */
export function getQuestionsByCourseId(courseId: string): Question[] {
  return QUESTIONS[courseId] ?? [];
}

// ==================== 小测配置 ====================

/** 根据课程 ID 获取小测配置，不存在返回 null */
export function getQuizConfig(courseId: string): QuizConfig | null {
  const course = getCourseById(courseId);
  return course?.quizConfig ?? null;
}

// ==================== 徽章与装扮 ====================

/** 获取所有徽章 */
export function getBadges(): Badge[] {
  return BADGES;
}

/** 根据 ID 获取徽章，不存在返回 null */
export function getBadgeById(id: string): Badge | null {
  return BADGES.find((b) => b.id === id) ?? null;
}

/** 获取所有装扮 */
export function getOutfits(): Outfit[] {
  return OUTFITS;
}

// ==================== 挑战 ====================

/** 获取所有挑战活动 */
export function getChallenges(): Challenge[] {
  return CHALLENGES;
}

// ==================== 勋章解锁逻辑 ====================

/** 勋章解锁条件类型 */
export type BadgeUnlockCondition = {
  badgeId: string;
  type: "course_completion" | "points_threshold" | "streak_days" | "accuracy_rate" | "course_count";
  value: number | string;
};

/** 勋章解锁条件配置 */
const BADGE_UNLOCK_CONDITIONS: BadgeUnlockCondition[] = [
  // 课程完成类
  { badgeId: "badge-first-course", type: "course_count", value: 1 },
  { badgeId: "badge-campus-safety", type: "course_completion", value: "school-safety" },
  { badgeId: "badge-anti-bully", type: "course_completion", value: "anti-bully" },
  { badgeId: "badge-network-safety", type: "course_completion", value: "internet" },

  // 秦皇岛海岸文化类
  { badgeId: "badge-shanhaiguan", type: "course_count", value: 3 },
  { badgeId: "badge-lighthouse", type: "points_threshold", value: 500 },
  { badgeId: "badge-coast-guard", type: "course_count", value: 5 },
  { badgeId: "badge-shell-collector", type: "course_count", value: 8 },

  // 综合成就类
  { badgeId: "badge-legal-master", type: "accuracy_rate", value: 80 },
  { badgeId: "badge-streak-7", type: "streak_days", value: 7 },
  { badgeId: "badge-streak-30", type: "streak_days", value: 30 },
  { badgeId: "badge-all-courses", type: "course_count", value: 12 }, // 所有课程数量
];

/** 根据条件判断是否应该解锁勋章 */
export function computeUnlockedBadges(
  completedCourseIds: string[],
  points: number,
  streak: number,
  accuracyRate: number,
): string[] {
  const unlocked: string[] = [];

  for (const cond of BADGE_UNLOCK_CONDITIONS) {
    let shouldUnlock = false;

    switch (cond.type) {
      case "course_completion":
        shouldUnlock = completedCourseIds.includes(cond.value as string);
        break;
      case "course_count":
        shouldUnlock = completedCourseIds.length >= (cond.value as number);
        break;
      case "points_threshold":
        shouldUnlock = points >= (cond.value as number);
        break;
      case "streak_days":
        shouldUnlock = streak >= (cond.value as number);
        break;
      case "accuracy_rate":
        shouldUnlock = accuracyRate >= (cond.value as number);
        break;
    }

    if (shouldUnlock) {
      unlocked.push(cond.badgeId);
    }
  }

  return unlocked;
}

/** 计算答题正确率 */
export function computeAccuracyRate(correctCount: number, totalCount: number): number {
  if (totalCount === 0) return 0;
  return Math.round((correctCount / totalCount) * 100);
}

/** 获取勋章解锁条件文本 */
export function getBadgeUnlockText(badgeId: string): string {
  const badge = getBadgeById(badgeId);
  return badge?.unlockCondition ?? "";
}
