import { createFileRoute, Link, useNavigate, notFound } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { AppHeader } from "@/components/AppHeader";
import { getCourseById, getQuestionsByCourseId, getQuizConfig } from "@/lib/content-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import {
  Play,
  Clock,
  Award,
  BookOpen,
  Target,
  ChevronRight,
  FileQuestion,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { useState, useEffect } from "react";

export const Route = createFileRoute("/quiz/$courseId/intro")({
  loader: ({ params }) => {
    const course = getCourseById(params.courseId);
    if (!course) throw notFound();
    const questions = getQuestionsByCourseId(params.courseId);
    // 课程存在但无题目时也抛出 notFound，显示小测准备中
    if (questions.length === 0) throw notFound();
    const quizConfig = getQuizConfig(params.courseId);
    return { course, questions, quizConfig };
  },
  component: QuizIntro,
  errorComponent: ({ error }) => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="出错了" />
      <div className="p-6 text-sm text-muted-foreground">{error.message}</div>
    </PhoneFrame>
  ),
  notFoundComponent: () => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="小测准备中" />
      <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
        <FileQuestion className="size-16 text-muted-foreground/50" />
        <p className="mt-4 text-base font-medium text-foreground">该课程暂无小测题目</p>
        <p className="mt-2 text-sm text-muted-foreground">小测正在准备中，请先学习其他课程</p>
        <Link
          to="/study"
          className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-brand px-4 py-2 text-sm font-medium text-brand-foreground"
        >
          <BookOpen className="size-4" /> 返回学习列表
        </Link>
      </div>
    </PhoneFrame>
  ),
});

function QuizIntro() {
  const { course, questions, quizConfig } = Route.useLoaderData();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setIsLoading(false), 100);
    return () => clearTimeout(timer);
  }, []);

  const questionCount = quizConfig?.questionCount ?? questions.length;
  const timeLimit = quizConfig?.timeLimitMinutes ?? Math.ceil(questionCount * 2);
  const passScore = quizConfig?.passScore ?? 60;

  // 加载态
  if (isLoading) {
    return (
      <PhoneFrame withTabBar={false}>
        <AppHeader title="小测准备" variant="brand" />
        <div className="flex flex-col items-center justify-center min-h-[60vh]">
          <Loader2 className="size-8 animate-spin text-brand" />
          <p className="mt-3 text-sm text-muted-foreground">正在准备小测内容...</p>
        </div>
      </PhoneFrame>
    );
  }

  return (
    <PhoneFrame withTabBar={false}>
      <AppHeader title={course.title} variant="brand" />

      {/* Hero */}
      <section className="bg-brand-gradient px-4 pb-6 pt-2 text-brand-foreground">
        <div className="flex items-center gap-3">
          <div className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-white/95 text-3xl shadow-soft">
            {course.emoji}
          </div>
          <div>
            <h1 className="text-lg font-extrabold">{course.title}</h1>
            <p className="text-xs text-white/85">{course.subtitle}</p>
          </div>
        </div>
      </section>

      {/* Quiz Info Cards */}
      <section className="px-4 pt-4 space-y-3">
        <div className="flex items-center gap-3 rounded-2xl bg-card p-4 shadow-soft">
          <div className="flex size-10 items-center justify-center rounded-full bg-brand-soft text-brand">
            <Target className="size-5" />
          </div>
          <div className="flex-1">
            <p className="text-xs text-muted-foreground">题目数量</p>
            <p className="text-lg font-bold text-foreground">{questionCount} 题</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-2xl bg-card p-4 shadow-soft">
          <div className="flex size-10 items-center justify-center rounded-full bg-gold-soft text-gold">
            <Clock className="size-5" />
          </div>
          <div className="flex-1">
            <p className="text-xs text-muted-foreground">预计时长</p>
            <p className="text-lg font-bold text-foreground">约 {timeLimit} 分钟</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-2xl bg-card p-4 shadow-soft">
          <div className="flex size-10 items-center justify-center rounded-full bg-success-soft text-success">
            <Award className="size-5" />
          </div>
          <div className="flex-1">
            <p className="text-xs text-muted-foreground">通关分数</p>
            <p className="text-lg font-bold text-foreground">{passScore} 分以上</p>
          </div>
        </div>
      </section>

      {/* Knowledge Tags */}
      {course.knowledgeCards.length > 0 && (
        <section className="px-4 pt-4">
          <h2 className="mb-2 text-sm font-bold text-foreground">📚 知识要点</h2>
          <div className="flex flex-wrap gap-2">
            {course.knowledgeCards.slice(0, 4).map((card: { id: string; title: string }) => (
              <span
                key={card.id}
                className="rounded-full bg-secondary px-3 py-1.5 text-xs text-muted-foreground"
              >
                {card.title}
              </span>
            ))}
          </div>
        </section>
      )}

      {/* Quiz Rules */}
      <section className="px-4 pt-4">
        <h2 className="mb-2 text-sm font-bold text-foreground">📋 小测规则</h2>
        <div className="rounded-2xl bg-secondary p-4 space-y-2 text-xs text-muted-foreground">
          <p>• 每题只有一次作答机会，请仔细思考</p>
          <p>• 答对题目可获得积分奖励</p>
          <p>• 全部答完后可查看答案解析</p>
          <p>• 达到通关分数可获得勋章奖励</p>
          {quizConfig?.allowRetry && <p>• 未通关可重新挑战</p>}
        </div>
      </section>

      {/* IP Encouragement */}
      <section className="mx-4 mt-4 flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card">
        <img
          src={blueIp}
          alt="蓝小秦"
          width={1024}
          height={1024}
          className="size-14 object-contain"
        />
        <div className="flex-1 rounded-2xl rounded-bl-none bg-brand-soft px-3 py-2">
          <p className="text-xs leading-relaxed text-foreground">
            加油！相信你一定能通关这次小测！遇到不确定的题目，记住我们学过的知识要点哦 ✨
          </p>
        </div>
      </section>

      {/* Bottom CTA */}
      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="mx-auto w-full max-w-[480px] border-t border-brand-soft bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
          <div className="flex gap-3">
            <Link
              to="/study/$courseId"
              params={{ courseId: course.id }}
              className="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-full border-2 border-brand bg-card text-sm font-bold text-brand"
            >
              <BookOpen className="size-4" /> 返回课程
            </Link>
            <button
              onClick={() => navigate({ to: "/quiz/$courseId", params: { courseId: course.id } })}
              className="flex h-12 flex-[1.6] items-center justify-center gap-1.5 rounded-full bg-gold-gradient text-sm font-bold text-gold-foreground shadow-soft"
            >
              <Play className="size-4 fill-current" /> 开始答题
            </button>
          </div>
        </div>
      </div>
    </PhoneFrame>
  );
}
