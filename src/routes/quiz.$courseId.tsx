import {
  createFileRoute,
  useNavigate,
  notFound,
  Link,
  Outlet,
  useRouterState,
} from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { AppHeader } from "@/components/AppHeader";
import {
  getCourseById,
  getQuestionsByCourseId,
  computeUnlockedBadges,
  computeAccuracyRate,
} from "@/lib/content-service";
import {
  saveQuizAttempt,
  generateAttemptId,
  getAgeGroupProgress,
  awardRewards,
  updateCourseProgress,
} from "@/lib/progress-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import { useEffect, useMemo, useState, useRef } from "react";
import {
  Check,
  X,
  Star,
  Shield,
  Bookmark,
  Clock,
  ChevronRight,
  Lightbulb,
  AlertTriangle,
  Scale,
  Gift,
  Image,
} from "lucide-react";

export const Route = createFileRoute("/quiz/$courseId")({
  loader: ({ params }) => {
    const course = getCourseById(params.courseId);
    const questions = getQuestionsByCourseId(params.courseId);
    if (!course || questions.length === 0) throw notFound();
    return { course, questions };
  },
  errorComponent: ({ error }) => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="出错了" />
      <div className="p-6 text-sm text-muted-foreground">{error.message}</div>
    </PhoneFrame>
  ),
  notFoundComponent: () => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="小测准备中" />
      <div className="p-6 text-sm text-muted-foreground">
        该课程暂无小测题目。
        <Link to="/study" className="ml-2 text-brand">
          返回学习
        </Link>
      </div>
    </PhoneFrame>
  ),
  component: QuizPage,
});

function QuizPage() {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const params = Route.useParams();
  if (pathname !== `/quiz/${params.courseId}`) {
    return <Outlet />;
  }

  return <QuizQuestionPage />;
}

function QuizQuestionPage() {
  const { course, questions } = Route.useLoaderData();
  const navigate = useNavigate();
  const [idx, setIdx] = useState(0);
  const [picks, setPicks] = useState<Record<string, string>>({});
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [seconds, setSeconds] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const startedAtRef = useRef<string>(new Date().toISOString());

  useEffect(() => {
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const q = questions[idx];
  const picked = picks[q.id];
  const isRevealed = revealed[q.id];
  const correct = picked === q.answer;

  const streak = useMemo(() => {
    let s = 0;
    for (const x of questions) {
      if (revealed[x.id] && picks[x.id] === x.answer) s++;
      else if (revealed[x.id]) s = 0;
    }
    return s;
  }, [picks, revealed, questions]);

  const pick = (k: string) => {
    if (isRevealed) return;
    setPicks((p) => ({ ...p, [q.id]: k }));
    setRevealed((r) => ({ ...r, [q.id]: true }));
  };

  const next = () => {
    if (idx < questions.length - 1) setIdx(idx + 1);
    else submit();
  };

  const submit = () => {
    // R4: 幂等锁，防止重复提交
    if (isSubmitting) return;
    setIsSubmitting(true);

    const correctCount = questions.filter(
      (x: { id: string; answer: string }) => picks[x.id] === x.answer,
    ).length;

    // 计算本次答题的连续答对数（从第一题开始连续答对的题数）
    let quizStreak = 0;
    for (const q of questions) {
      if (picks[q.id] === q.answer) {
        quizStreak++;
      } else {
        break; // 遇到错题就中断
      }
    }

    // R5: 未答题使用 null，不伪造 A
    const answers = questions.map((q: { id: string; answer: string; score: number }) => ({
      questionId: q.id,
      selectedAnswer: (picks[q.id] ?? null) as "A" | "B" | "C" | "D" | null,
      isCorrect: picks[q.id] === q.answer,
      earnedPoints: picks[q.id] === q.answer ? q.score : 0,
    }));

    const earnedPoints = answers.reduce(
      (sum: number, a: { earnedPoints: number }) => sum + a.earnedPoints,
      0,
    );
    const reviewQuestionIds = questions
      .filter((q: { id: string; answer: string }) => picks[q.id] !== q.answer)
      .map((q: { id: string }) => q.id);

    // 收集题目级别的徽章（rewardId）
    const questionBadgeIds: string[] = [];
    for (const q of questions) {
      if (picks[q.id] === q.answer && q.rewardId) {
        questionBadgeIds.push(q.rewardId);
      }
    }

    // R2/R3: 先读取 pre-save snapshot，计算奖励后再保存
    const preSaveProgress = getAgeGroupProgress(course.ageGroup);

    // 标记课程完成状态
    updateCourseProgress(course.id, "completed", undefined, course.ageGroup);

    // 计算课程完成类勋章解锁（基于 pre-save + 本次）
    const completedCourseIds = Object.entries(getAgeGroupProgress(course.ageGroup).courseProgress)
      .filter(([_, cp]) => cp.status === "completed")
      .map(([courseId]) => courseId);

    // 从 pre-save attempts 计算正确率，再加上本次
    let totalCorrect = 0;
    let totalQuestions = 0;
    for (const attempts of Object.values(preSaveProgress.quizAttempts)) {
      for (const attempt of attempts) {
        totalCorrect += attempt.correctCount;
        totalQuestions += attempt.totalQuestions;
      }
    }
    totalCorrect += correctCount;
    totalQuestions += questions.length;

    const unlockedBadgeIds = computeUnlockedBadges(
      completedCourseIds,
      preSaveProgress.points + earnedPoints,
      preSaveProgress.streak,
      computeAccuracyRate(totalCorrect, totalQuestions),
    );

    // R3: 合并题目徽章 + 计算徽章，写入 attempt
    const allEarnedBadgeIds = [...questionBadgeIds];
    for (const badgeId of unlockedBadgeIds) {
      if (!allEarnedBadgeIds.includes(badgeId)) {
        allEarnedBadgeIds.push(badgeId);
      }
    }

    // 保存答题记录（包含完整 earnedBadgeIds）
    saveQuizAttempt({
      attemptId: generateAttemptId(),
      courseId: course.id,
      ageGroup: course.ageGroup,
      startedAt: startedAtRef.current,
      submittedAt: new Date().toISOString(),
      elapsedSeconds: seconds,
      totalQuestions: questions.length,
      correctCount,
      quizStreak,
      answers,
      earnedPoints,
      earnedBadgeIds: allEarnedBadgeIds,
      reviewQuestionIds,
    });

    // 授予新解锁的勋章（积分已在 saveQuizAttempt 中更新，此处只授予新勋章）
    const newBadgeIds = unlockedBadgeIds.filter(
      (id) => !preSaveProgress.earnedBadgeIds.includes(id),
    );
    if (newBadgeIds.length > 0) {
      awardRewards(0, newBadgeIds);
    }

    navigate({
      to: "/quiz/$courseId/result",
      params: { courseId: course.id },
      search: { c: correctCount, t: seconds, n: questions.length },
    });
  };

  const time = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
  const progress = ((idx + 1) / questions.length) * 100;

  return (
    <PhoneFrame withTabBar={false}>
      {/* 顶部蓝色头条 */}
      <header className="sticky top-0 z-30 bg-brand-gradient px-4 pb-4 pt-3 text-brand-foreground">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate({ to: "/study/$courseId", params: { courseId: course.id } })}
            className="flex size-9 items-center justify-center rounded-full bg-white/20"
          >
            <ChevronRight className="size-5 rotate-180" />
          </button>
          <div className="flex-1">
            <p className="text-sm font-bold">开始答题</p>
            <p className="text-[11px] text-white/80">
              第 {idx + 1} 题 / 共 {questions.length} 题
            </p>
          </div>
          <div className="flex items-center gap-1 rounded-full bg-white/20 px-2.5 py-1 text-xs">
            <Clock className="size-3.5" /> {time}
          </div>
          <button
            onClick={submit}
            className="rounded-full bg-gold-gradient px-3 py-1.5 text-xs font-bold text-gold-foreground"
          >
            交卷
          </button>
        </div>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/25">
          <div
            className="h-full rounded-full bg-warn-soft transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>

        {/* IP + 状态条 */}
        <div className="mt-3 flex items-center gap-3">
          <img
            src={blueIp}
            alt="蓝小秦"
            width={1024}
            height={1024}
            className="size-14 object-contain drop-shadow"
          />
          <div className="flex-1 rounded-2xl rounded-bl-none bg-white/95 px-3 py-2 text-foreground">
            <p className="text-xs">认真思考哦，你一定可以选对的！</p>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="flex items-center gap-1 text-warn-soft">
              <Star className="size-4 fill-current" />
              <span className="text-sm font-bold">{q.score}</span>
            </div>
            <span className="text-[10px] text-white/80">本题分值</span>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="flex items-center gap-1 text-warn-soft">
              <Shield className="size-4 fill-current" />
              <span className="text-sm font-bold">{streak}</span>
            </div>
            <span className="text-[10px] text-white/80">连续正确</span>
          </div>
        </div>
      </header>

      {/* 题干卡片 */}
      <section className="mx-4 mt-4 rounded-2xl border border-brand-soft bg-card p-4 shadow-card">
        <span className="inline-block rounded-full bg-brand-soft px-2.5 py-0.5 text-[10px] font-medium text-brand">
          {q.type === "single" ? "单选题" : q.type === "multiple" ? "多选题" : "判断题"}
        </span>
        <p className="mt-3 text-base font-semibold leading-relaxed text-foreground">{q.stem}</p>
        {q.scenario && (
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{q.scenario}</p>
        )}
        {/* 场景图片占位符 - 更友好的展示 */}
        {q.imagePrompt ? (
          <div className="mt-3 rounded-xl bg-brand-soft/40 p-4">
            <div className="flex items-center justify-center gap-3">
              <div className="flex size-12 items-center justify-center rounded-xl bg-white/80 text-brand">
                <Image className="size-6" />
              </div>
              <div className="flex-1">
                <p className="text-xs font-medium text-foreground">情景图片</p>
                <p className="mt-1 text-[11px] text-muted-foreground">{q.imagePrompt}</p>
              </div>
            </div>
          </div>
        ) : (
          <div className="mt-3 rounded-xl bg-secondary/50 p-4">
            <div className="flex items-center justify-center gap-2 text-muted-foreground">
              <Image className="size-4" />
              <span className="text-xs">图片生成中...</span>
            </div>
          </div>
        )}
      </section>

      {/* 选项 */}
      <section className="space-y-2.5 px-4 pt-3">
        {q.options.map((o: { key: string; text: string }) => {
          const chosen = picked === o.key;
          const isCorrect = isRevealed && o.key === q.answer;
          const isWrong = isRevealed && chosen && !correct;
          return (
            <button
              key={o.key}
              onClick={() => pick(o.key)}
              className={`flex w-full items-center gap-3 rounded-2xl border-2 bg-card p-3 text-left transition ${
                isCorrect
                  ? "border-success bg-success-soft"
                  : isWrong
                    ? "border-destructive bg-pink-soft"
                    : chosen
                      ? "border-brand bg-brand-soft"
                      : "border-brand-soft hover:border-brand"
              }`}
            >
              <div
                className={`flex size-10 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                  isCorrect
                    ? "bg-success text-success-foreground"
                    : isWrong
                      ? "bg-destructive text-destructive-foreground"
                      : chosen
                        ? "bg-brand text-brand-foreground"
                        : "bg-brand-soft text-brand"
                }`}
              >
                {o.key}
              </div>
              <span className="flex-1 text-sm text-foreground">{o.text}</span>
              {isCorrect && <Check className="size-5 text-success" />}
              {isWrong && <X className="size-5 text-destructive" />}
            </button>
          );
        })}
      </section>

      {/* 解析 */}
      {isRevealed ? (
        <section className="mx-4 mt-4 space-y-3">
          {/* 状态标题 */}
          <div className="flex items-center gap-2 text-brand">
            <Shield className="size-4" />
            <span className="text-xs font-bold">
              {correct ? "答对啦！法治小贴士" : "再想想 · 法治小贴士"}
            </span>
          </div>

          {/* 解析说明 */}
          <div className="rounded-2xl bg-brand-soft/60 p-3">
            <p className="text-xs leading-relaxed text-foreground">{q.explanation}</p>
          </div>

          {/* 风险提示 */}
          {q.riskTip && (
            <div className="flex items-start gap-2 rounded-2xl bg-pink-soft p-3">
              <AlertTriangle className="size-4 shrink-0 text-destructive" />
              <div>
                <p className="text-xs font-bold text-destructive">风险提示</p>
                <p className="mt-0.5 text-[11px] leading-relaxed text-foreground">{q.riskTip}</p>
              </div>
            </div>
          )}

          {/* 法律小贴士 */}
          {q.legalTip && (
            <div className="flex items-start gap-2 rounded-2xl bg-success-soft p-3">
              <Scale className="size-4 shrink-0 text-success" />
              <div>
                <p className="text-xs font-bold text-success">法律小贴士</p>
                <p className="mt-0.5 text-[11px] leading-relaxed text-foreground">{q.legalTip}</p>
              </div>
            </div>
          )}

          {/* 奖励反馈 */}
          {correct && (
            <div className="flex items-center gap-2 rounded-2xl bg-gold-soft p-3">
              <Gift className="size-4 text-warn" />
              <div className="flex-1">
                <p className="text-xs font-bold text-foreground">答对了！获得奖励</p>
                <p className="mt-0.5 text-[11px] text-muted-foreground">积分 +{q.score}</p>
              </div>
              <div className="flex items-center gap-1 text-warn">
                <Star className="size-4 fill-current" />
                <span className="text-sm font-bold">{q.score}</span>
              </div>
            </div>
          )}
        </section>
      ) : (
        <section className="mx-4 mt-4 flex items-start gap-2 rounded-2xl bg-gold-soft p-3">
          <Lightbulb className="size-4 shrink-0 text-warn" />
          <div>
            <p className="text-xs font-bold text-foreground">小提示</p>
            <p className="mt-0.5 text-[11px] leading-relaxed text-muted-foreground">
              {q.blueIpText}
            </p>
          </div>
          <img
            src={pinkIp}
            alt=""
            width={1024}
            height={1024}
            loading="lazy"
            className="ml-auto size-12 shrink-0 object-contain"
          />
        </section>
      )}

      {/* 底部按钮 */}
      <div className="h-28" />
      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="mx-auto w-full max-w-[480px] border-t border-brand-soft bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
          <div className="flex items-center gap-3">
            <button
              onClick={() => idx > 0 && setIdx(idx - 1)}
              disabled={idx === 0}
              className="h-11 rounded-full border-2 border-brand-soft bg-card px-5 text-sm font-medium text-foreground disabled:opacity-40"
            >
              上一题
            </button>
            <button
              onClick={next}
              disabled={!isRevealed}
              className="h-11 flex-1 rounded-full bg-brand-gradient text-sm font-bold text-brand-foreground shadow-soft disabled:opacity-50"
            >
              {idx === questions.length - 1 ? "交卷查看结果" : "下一题"}
            </button>
            <button className="flex h-11 items-center gap-1 rounded-full border-2 border-gold bg-gold-soft px-3 text-xs font-bold text-gold-foreground">
              <Bookmark className="size-3.5" /> 收藏
            </button>
          </div>
        </div>
      </div>
    </PhoneFrame>
  );
}
