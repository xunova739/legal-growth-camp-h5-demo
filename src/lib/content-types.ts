// 法治成长营一期内容与素材字段数据合同
// 所有类型设计为本地 mock 数据优先，不引入后端依赖

// ==================== 基础枚举 ====================

/** 年龄段 */
export type AgeGroup = "primary" | "junior" | "senior" | "college";

/** 审核状态 */
export type ReviewStatus = "draft" | "pending" | "approved" | "rejected";

/** 题目类型 */
export type QuestionType = "single" | "multiple" | "judge";

/** 课程难度 */
export type Difficulty = "入门" | "进阶" | "挑战";

/** 主题颜色 */
export type ThemeColor = "blue" | "pink" | "gold" | "green";

// ==================== 选项类型 ====================

/** 题目选项 */
export type QuestionOption = {
  key: "A" | "B" | "C" | "D";
  text: string;
};

// ==================== IP与素材配置 ====================

/** IP 插槽配置 - 用于蓝粉 IP 在题目中的位置和台词 */
export type IpSlotConfig = {
  /** IP 角色: blue(蓝) 或 pink(粉) */
  ip: "blue" | "pink";
  /** 插槽位置: intro/hint/explanation/result 等 */
  slot: string;
  /** IP 台词内容 */
  text: string;
  /** IP 表情/动作提示 */
  expression?: string;
};

/** 图片生成提示词配置 */
export type PromptConfig = {
  /** 主图提示词 */
  imagePrompt: string;
  /** 背景提示词 */
  backgroundPrompt: string;
  /** 负向提示词（排除内容） */
  negativePrompt: string;
  /** 风格标签 */
  style: string;
};

/** 奖励配置 */
export type RewardConfig = {
  /** 基础分数 */
  baseScore: number;
  /** 奖励积分 */
  bonusPoints?: number;
  /** 关联徽章 ID */
  badgeId?: string;
  /** 关联装扮 ID */
  outfitId?: string;
};

// ==================== 题目类型 ====================

/** 题目完整定义 */
export type Question = {
  id: string;
  type: QuestionType;
  /** 题干 */
  stem: string;
  /** 情景描述（案例背景） */
  scenario: string;
  /** 四个选项 */
  options: [QuestionOption, QuestionOption, QuestionOption, QuestionOption];
  /** 正确答案 */
  answer: "A" | "B" | "C" | "D";
  /** 解析说明 */
  explanation: string;
  /** 风险提示 */
  riskTip: string;
  /** 法律小贴士 */
  legalTip: string;
  /** 蓝 IP 台词 */
  blueIpText: string;
  /** 粉 IP 台词 */
  pinkIpText: string;
  /** 图片提示词配置 */
  imagePrompt: string;
  backgroundPrompt: string;
  negativePrompt: string;
  style: string;
  /** 资源绑定 ID */
  assetBinding?: string;
  /** IP 插槽配置列表 */
  ipSlots: IpSlotConfig[];
  /** 审核状态 */
  reviewStatus: ReviewStatus;
  /** 本题分值 */
  score: number;
  /** 奖励配置 ID（可为空，题目奖励通过积分体现） */
  rewardId: string | null;
};

// ==================== 课程类型 ====================

/** 知识卡片 */
export type KnowledgeCard = {
  id: string;
  title: string;
  content: string;
  emoji?: string;
};

/** 小测配置 */
export type QuizConfig = {
  /** 题目数量 */
  questionCount: number;
  /** 时间限制（分钟） */
  timeLimitMinutes?: number;
  /** 是否允许重做 */
  allowRetry?: boolean;
  /** 通过分数 */
  passScore?: number;
};

/** 课程完整定义 */
export type Course = {
  id: string;
  /** 所属年龄段 */
  ageGroup: AgeGroup;
  /** 所属主题 ID */
  themeId: string;
  title: string;
  subtitle: string;
  durationMinutes: number;
  difficulty: Difficulty;
  /** 学习目标 */
  learningGoals: string[];
  /** 情景导入 */
  scenarioIntro: {
    title: string;
    description: string;
    imagePrompt?: string;
  };
  /** 知识卡片列表 */
  knowledgeCards: KnowledgeCard[];
  /** 法律小贴士 */
  legalTip: string;
  /** 标签 */
  tags: string[];
  /** 小测配置 */
  quizConfig?: QuizConfig;
  /** 关联课程 ID */
  relatedCourseIds?: string[];
  /** 课程封面 emoji */
  emoji?: string;
  /** 主题颜色 */
  color?: ThemeColor;
};

// ==================== 主题类型 ====================

/** 主题完整定义 */
export type Theme = {
  id: string;
  title: string;
  subtitle: string;
  emoji: string;
  color: ThemeColor;
  /** 适用年龄段列表 */
  ageGroups: AgeGroup[];
  /** 主题简介 */
  description: string;
  /** 该主题下的课程 ID 列表 */
  courseIds: string[];
};

// ==================== 挑战类型 ====================

/** 挑战活动定义 */
export type Challenge = {
  id: string;
  title: string;
  desc: string;
  reward: string;
  emoji: string;
  color: ThemeColor;
};

// ==================== 勋章与装扮 ====================

/** 勋章完整定义 */
export type Badge = {
  id: string;
  name: string;
  emoji: string;
  /** 勋章描述 */
  description?: string;
  /** 解锁条件 */
  unlockCondition?: string;
  /** 是否已获得（本地进度） */
  got?: boolean;
};

/** 装扮完整定义 */
export type Outfit = {
  id: string;
  name: string;
  /** IP 类型 */
  ipType: "blue" | "pink";
  /** 装扮名称 */
  outfitName: string;
  /** 解锁条件 */
  unlockCondition: string;
  /** 是否已解锁（本地进度） */
  unlocked?: boolean;
  /** 装扮描述 */
  description?: string;
};

// ==================== 年龄段展示配置 ====================

/** 年龄段展示配置 */
export type AgeGroupDisplay = {
  id: AgeGroup;
  title: string;
  tag: string;
  desc: string;
  emoji: string;
};
