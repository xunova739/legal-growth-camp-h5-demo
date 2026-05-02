// 法治成长营 mock 数据
export type AgeGroup = "primary" | "junior" | "senior" | "college";

export const AGE_GROUPS: { id: AgeGroup; title: string; tag: string; desc: string; emoji: string }[] = [
  { id: "primary", title: "小学生", tag: "趣味启蒙", desc: "动画+游戏，快乐学法律", emoji: "🎈" },
  { id: "junior", title: "初中生", tag: "青春挑战", desc: "案例+互动，校园法律守护", emoji: "🎒" },
  { id: "senior", title: "高中生", tag: "案例提升", desc: "深度案例，提升法治素养", emoji: "📚" },
  { id: "college", title: "大学生", tag: "权益成长", desc: "权益保护，走向社会", emoji: "🎓" },
];

export type Course = {
  id: string;
  title: string;
  subtitle: string;
  emoji: string;
  color: "blue" | "pink" | "gold" | "green";
  duration: string;
  lessons: number;
  difficulty: "入门" | "进阶" | "挑战";
  tag: string;
};

export const COURSES: Course[] = [
  { id: "school-safety", title: "校园安全", subtitle: "未成年人保护法", emoji: "🛡️", color: "blue", duration: "15 分钟", lessons: 5, difficulty: "入门", tag: "热门" },
  { id: "anti-bully", title: "反对欺凌", subtitle: "做勇敢的小卫士", emoji: "💪", color: "pink", duration: "12 分钟", lessons: 4, difficulty: "入门", tag: "推荐" },
  { id: "internet", title: "网络安全", subtitle: "文明上网小达人", emoji: "🌐", color: "green", duration: "18 分钟", lessons: 6, difficulty: "进阶", tag: "新课" },
  { id: "traffic", title: "交通法规", subtitle: "安全出行每一天", emoji: "🚦", color: "gold", duration: "10 分钟", lessons: 4, difficulty: "入门", tag: "" },
  { id: "ip-rights", title: "知识产权", subtitle: "尊重原创从我做起", emoji: "📖", color: "blue", duration: "20 分钟", lessons: 6, difficulty: "挑战", tag: "" },
  { id: "consumer", title: "消费维权", subtitle: "做聪明的小消费者", emoji: "🛍️", color: "pink", duration: "15 分钟", lessons: 5, difficulty: "进阶", tag: "" },
];

export type Question = {
  id: string;
  type: "single";
  stem: string;
  options: { key: "A" | "B" | "C" | "D"; text: string }[];
  answer: "A" | "B" | "C" | "D";
  score: number;
  hint: string;
  explanation: string;
};

export const QUESTIONS: Record<string, Question[]> = {
  "school-safety": [
    {
      id: "q1", type: "single", score: 100,
      stem: "小明在学校被同学故意推倒，导致手臂受伤。根据《中华人民共和国未成年人保护法》，学校应该（ ）。",
      options: [
        { key: "A", text: "不管这件事，反正不是老师做的" },
        { key: "B", text: "及时处理，保护学生的安全和健康" },
        { key: "C", text: "只批评受伤的小明不小心" },
        { key: "D", text: "让双方家长自己解决" },
      ],
      answer: "B",
      hint: "学校对在校学生人身安全负有保护责任。",
      explanation: "《未成年人保护法》第三十九条规定：学校应当关心、爱护学生，对学生在校期间的人身安全和健康负责。",
    },
    {
      id: "q2", type: "single", score: 120,
      stem: "在校园里发现同学打架，正确做法是（ ）。",
      options: [
        { key: "A", text: "围观看热闹" },
        { key: "B", text: "立刻报告老师或保安" },
        { key: "C", text: "录视频发到网上" },
        { key: "D", text: "假装没看到" },
      ],
      answer: "B",
      hint: "未成年人保护需要每个人参与。",
      explanation: "及时报告大人是最安全也最有效的做法，能避免事态升级。",
    },
    {
      id: "q3", type: "single", score: 100,
      stem: "下列属于校园欺凌的是（ ）。",
      options: [
        { key: "A", text: "同学之间正常的玩耍" },
        { key: "B", text: "老师批评犯错的同学" },
        { key: "C", text: "故意起侮辱性绰号、孤立排挤" },
        { key: "D", text: "课堂上的小组讨论" },
      ],
      answer: "C",
      hint: "校园欺凌包含言语和心理伤害。",
      explanation: "起侮辱性绰号、孤立、排挤都属于精神欺凌，同样违反法律和校规。",
    },
    {
      id: "q4", type: "single", score: 120,
      stem: "面对欺凌时，下列做法不正确的是（ ）。",
      options: [
        { key: "A", text: "勇敢说不并寻求帮助" },
        { key: "B", text: "告诉父母和老师" },
        { key: "C", text: "忍气吞声不告诉任何人" },
        { key: "D", text: "记住时间地点保留证据" },
      ],
      answer: "C",
      hint: "沉默只会助长欺凌行为。",
      explanation: "沉默会让欺凌升级。要勇敢求助，并保留证据，让大人来帮助处理。",
    },
    {
      id: "q5", type: "single", score: 100,
      stem: "未成年人是指未满（ ）周岁的公民。",
      options: [{ key: "A", text: "16" }, { key: "B", text: "18" }, { key: "C", text: "20" }, { key: "D", text: "14" }],
      answer: "B",
      hint: "翻翻《未成年人保护法》第二条。",
      explanation: "《未成年人保护法》第二条：本法所称未成年人是指未满十八周岁的公民。",
    },
  ],
};

export const BADGES = [
  { id: "b1", name: "校园守护", emoji: "🛡️", got: true },
  { id: "b2", name: "勇敢之星", emoji: "⭐", got: true },
  { id: "b3", name: "网络达人", emoji: "🌐", got: true },
  { id: "b4", name: "法治新芽", emoji: "🌱", got: true },
  { id: "b5", name: "海岸卫士", emoji: "🌊", got: true },
  { id: "b6", name: "灯塔之光", emoji: "🗼", got: true },
  { id: "b7", name: "贝壳收藏", emoji: "🐚", got: false },
  { id: "b8", name: "山海关印", emoji: "🏯", got: false },
];

export const CHALLENGES = [
  { id: "c1", title: "每日一题", desc: "连续答题领勋章", reward: "+50", emoji: "📅", color: "blue" },
  { id: "c2", title: "寻宝挑战", desc: "收集 3 把法治钥匙", reward: "宝箱", emoji: "🗝️", color: "gold", soon: true },
  { id: "c3", title: "限时小测", desc: "5 分钟答 10 题", reward: "+200", emoji: "⏱️", color: "pink" },
  { id: "c4", title: "通关 PK", desc: "和小伙伴一较高下", reward: "证书", emoji: "🏆", color: "green", soon: true },
];
