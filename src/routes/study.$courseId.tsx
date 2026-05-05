import { createFileRoute, Link, useNavigate, notFound } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { AppHeader } from "@/components/AppHeader";
import {
  getCourseById,
  getCourseLessons,
  getCourseDuration,
  getQuestionsByCourseId,
} from "@/lib/content-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import {
  Play,
  BookOpen,
  Clock,
  Star,
  Lock,
  Target,
  Lightbulb,
  Award,
  ChevronRight,
  Sparkles,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { useState, useEffect } from "react";

export const Route = createFileRoute("/study/$courseId")({
  loader: ({ params }) => {
    const course = getCourseById(params.courseId);
    if (!course) throw notFound();
    return { course };
  },
  errorComponent: ({ error }) => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="出错了" />
      <div className="p-6 text-sm text-muted-foreground">{error.message}</div>
    </PhoneFrame>
  ),
  notFoundComponent: () => (
    <PhoneFrame withTabBar={false}>
      <AppHeader title="课程不存在" />
      <div className="p-6 text-sm text-muted-foreground">
        没有找到这门课程。
        <Link to="/study" className="ml-2 text-brand">
          返回学习
        </Link>
      </div>
    </PhoneFrame>
  ),
  component: CourseDetail,
});

function CourseDetail() {
  const { course } = Route.useLoaderData();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    // 模拟短暂加载以展示加载态（实际项目中可移除）
    const timer = setTimeout(() => setIsLoading(false), 100);
    return () => clearTimeout(timer);
  }, []);

  const questions = getQuestionsByCourseId(course.id);
  const hasQuiz = questions.length > 0;

  // Related courses - 错误处理
  let relatedCourses: { id: string; title: string; subtitle: string; emoji?: string }[] = [];
  try {
    relatedCourses =
      course.relatedCourseIds
        ?.map((id: string) => {
          const c = getCourseById(id);
          return c ? { id: c.id, title: c.title, subtitle: c.subtitle, emoji: c.emoji } : null;
        })
        .filter((c): c is NonNullable<typeof c> => c !== null) ?? [];
  } catch {
    setHasError(true);
  }

  // 加载态
  if (isLoading) {
    return (
      <PhoneFrame withTabBar={false}>
        <AppHeader title="课程详情" variant="brand" />
        <div className="flex flex-col items-center justify-center min-h-[60vh]">
          <Loader2 className="size-8 animate-spin text-brand" />
          <p className="mt-3 text-sm text-muted-foreground">正在加载课程内容...</p>
        </div>
      </PhoneFrame>
    );
  }

  // 异常态
  if (hasError) {
    return (
      <PhoneFrame withTabBar={false}>
        <AppHeader title="出错了" variant="brand" />
        <div className="flex flex-col items-center justify-center min-h-[60vh] px-6 text-center">
          <AlertTriangle className="size-12 text-muted-foreground/50" />
          <p className="mt-4 text-base font-medium text-foreground">课程内容加载遇到问题</p>
          <p className="mt-2 text-sm text-muted-foreground">请尝试返回学习列表重新选择</p>
          <Link
            to="/study"
            className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-brand px-4 py-2 text-sm font-medium text-brand-foreground"
          >
            <BookOpen className="size-4" /> 返回学习列表
          </Link>
        </div>
      </PhoneFrame>
    );
  }

  return (
    <PhoneFrame withTabBar={false}>
      <AppHeader title={course.title} variant="brand" />

      {/* Hero */}
      <section className="bg-brand-gradient px-4 pb-6 pt-2 text-brand-foreground">
        <div className="flex items-start gap-4">
          <div className="flex size-20 shrink-0 items-center justify-center rounded-2xl bg-white/95 text-5xl shadow-soft">
            {course.emoji}
          </div>
          <div className="flex-1">
            <h1 className="text-xl font-extrabold">{course.title}</h1>
            <p className="mt-1 text-xs text-white/85">{course.subtitle}</p>
            <div className="mt-3 flex items-center gap-3 text-[11px]">
              <span className="rounded-full bg-white/20 px-2 py-0.5">
                📚 {getCourseLessons(course)} 课
              </span>
              <span className="rounded-full bg-white/20 px-2 py-0.5">
                ⏱ {getCourseDuration(course)}
              </span>
              <span className="rounded-full bg-gold-gradient px-2 py-0.5 font-bold text-gold-foreground">
                {course.difficulty}
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* IP 引导 */}
      <section className="mx-4 -mt-4 flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card">
        <img
          src={blueIp}
          alt="蓝小秦"
          width={1024}
          height={1024}
          className="size-14 object-contain"
        />
        <div className="flex-1 rounded-2xl rounded-bl-none bg-brand-soft px-3 py-2">
          <p className="text-xs leading-relaxed text-foreground">
            欢迎来到「{course.title}」！我会陪你一起把知识点轻松拿下 ✨
          </p>
        </div>
      </section>

      {/* 学习目标 */}
      {course.learningGoals.length > 0 && (
        <section className="px-4 pt-5">
          <h2 className="mb-2 text-sm font-bold text-foreground">🎯 学习目标</h2>
          <div className="rounded-2xl bg-card p-4 shadow-soft">
            <ul className="space-y-2">
              {course.learningGoals.slice(0, 3).map((goal: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-xs text-foreground">
                  <Target className="size-4 shrink-0 mt-0.5 text-brand" />
                  <span>{goal}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      {/* 情景导入 */}
      {course.scenarioIntro && (
        <section className="px-4 pt-5">
          <h2 className="mb-2 text-sm font-bold text-foreground">📖 情景导入</h2>
          <div className="rounded-2xl bg-card p-4 shadow-soft">
            <h3 className="text-sm font-semibold text-foreground mb-2">
              {course.scenarioIntro.title}
            </h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              {course.scenarioIntro.description}
            </p>
            {course.scenarioIntro.imagePrompt && (
              <div className="mt-3 rounded-xl bg-secondary p-3 text-xs text-muted-foreground italic">
                🖼️ {course.scenarioIntro.imagePrompt}
              </div>
            )}
          </div>
        </section>
      )}

      {/* 知识讲解 */}
      {course.knowledgeCards.length > 0 && (
        <section className="px-4 pt-5">
          <h2 className="mb-3 text-sm font-bold text-foreground">💡 知识讲解</h2>
          <div className="space-y-2">
            {course.knowledgeCards
              .slice(0, 4)
              .map((card: { id: string; title: string; content: string; emoji?: string }) => (
                <div key={card.id} className="rounded-2xl bg-card p-3 shadow-soft">
                  <div className="flex items-start gap-3">
                    <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-sm">
                      {card.emoji ?? "📝"}
                    </div>
                    <div className="flex-1">
                      <h3 className="text-sm font-semibold text-foreground">{card.title}</h3>
                      <p className="mt-1 text-xs text-muted-foreground leading-relaxed">
                        {card.content}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
          </div>
        </section>
      )}

      {/* 法律小贴士 */}
      {course.legalTip && (
        <section className="px-4 pt-5">
          <h2 className="mb-2 text-sm font-bold text-foreground">⚖️ 法律小贴士</h2>
          <div className="rounded-2xl border-2 border-gold bg-gold-soft p-4">
            <div className="flex items-start gap-3">
              <Lightbulb className="size-5 shrink-0 text-gold" />
              <p className="text-xs text-foreground leading-relaxed">{course.legalTip}</p>
            </div>
          </div>
        </section>
      )}

      {/* 本课收获 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">🎁 本课收获</h2>
        <div className="flex flex-wrap gap-2">
          {course.tags.map((tag: string) => (
            <span
              key={tag}
              className="rounded-full bg-secondary px-3 py-1.5 text-xs text-muted-foreground"
            >
              {tag}
            </span>
          ))}
          <span className="rounded-full bg-success-soft px-3 py-1.5 text-xs text-success">
            +积分
          </span>
          {hasQuiz && (
            <span className="rounded-full bg-brand-soft px-3 py-1.5 text-xs text-brand">
              🏅 勋章
            </span>
          )}
        </div>
      </section>

      {/* 相关课程 */}
      {relatedCourses.length > 0 && (
        <section className="px-4 pt-5 pb-20">
          <h2 className="mb-3 text-sm font-bold text-foreground">🔗 相关课程</h2>
          <div className="space-y-2">
            {relatedCourses.map(
              (related: { id: string; title: string; subtitle: string; emoji?: string }) => (
                <Link
                  key={related!.id}
                  to="/study/$courseId"
                  params={{ courseId: related!.id }}
                  className="flex items-center gap-3 rounded-2xl bg-card p-3 shadow-soft"
                >
                  <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft text-2xl">
                    {related!.emoji}
                  </div>
                  <div className="flex-1">
                    <h3 className="text-sm font-semibold text-foreground">{related!.title}</h3>
                    <p className="text-xs text-muted-foreground">{related!.subtitle}</p>
                  </div>
                  <ChevronRight className="size-4 text-muted-foreground" />
                </Link>
              ),
            )}
          </div>
        </section>
      )}

      {/* 底部 CTA */}
      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="mx-auto w-full max-w-[480px] border-t border-brand-soft bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
          {hasQuiz ? (
            <div className="flex gap-3">
              <button className="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-full border-2 border-brand bg-card text-sm font-bold text-brand">
                <BookOpen className="size-4" /> 查看讲义
              </button>
              <button
                onClick={() =>
                  navigate({ to: "/quiz/$courseId/intro", params: { courseId: course.id } })
                }
                className="flex h-12 flex-[1.6] items-center justify-center gap-1.5 rounded-full bg-gold-gradient text-sm font-bold text-gold-foreground shadow-soft"
              >
                <Play className="size-4 fill-current" /> 开始小测
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <div className="flex h-12 w-full items-center justify-center gap-1.5 rounded-full bg-secondary text-sm font-bold text-muted-foreground">
                <Lock className="size-4" /> 即将上线
              </div>
              <p className="text-center text-[10px] text-muted-foreground">
                <Clock className="mr-1 inline size-3" /> 该课程小测准备中，先看看其他课程吧
              </p>
              <Link to="/study" className="text-brand text-xs font-medium">
                返回学习列表
              </Link>
            </div>
          )}
        </div>
      </div>
    </PhoneFrame>
  );
}
