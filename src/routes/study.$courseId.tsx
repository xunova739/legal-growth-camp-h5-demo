import { createFileRoute, Link, useNavigate, notFound } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { AppHeader } from "@/components/AppHeader";
import { COURSES, QUESTIONS } from "@/lib/mock-data";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import { Play, BookOpen, Clock, Star, Lock } from "lucide-react";

export const Route = createFileRoute("/study/$courseId")({
  loader: ({ params }) => {
    const course = COURSES.find((c) => c.id === params.courseId);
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
  const hasQuiz = !!QUESTIONS[course.id];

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
              <span className="rounded-full bg-white/20 px-2 py-0.5">📚 {course.lessons} 课</span>
              <span className="rounded-full bg-white/20 px-2 py-0.5">⏱ {course.duration}</span>
              <span className="rounded-full bg-gold-gradient px-2 py-0.5 font-bold text-gold-foreground">
                {course.difficulty}
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* IP 引导 */}
      <section className="mx-4 -mt-4 flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card">
        <img src={blueIp} alt="蓝小秦" width={1024} height={1024} className="size-14 object-contain" />
        <div className="flex-1 rounded-2xl rounded-bl-none bg-brand-soft px-3 py-2">
          <p className="text-xs leading-relaxed text-foreground">
            欢迎来到「{course.title}」！我会陪你一起把 {course.lessons} 个小关卡轻松拿下 ✨
          </p>
        </div>
      </section>

      {/* 课程介绍 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">📖 课程介绍</h2>
        <p className="rounded-2xl bg-secondary p-3 text-xs leading-relaxed text-muted-foreground">
          通过情景案例 + 互动答题，学习与"{course.title}"相关的法律常识，培养自我保护意识。完成全部小关后可获得专属勋章和成长积分。
        </p>
      </section>

      {/* 关卡列表 */}
      <section className="px-4 pt-5">
        <h2 className="mb-3 text-sm font-bold text-foreground">🎯 学习关卡</h2>
        <div className="space-y-2">
          {Array.from({ length: course.lessons }).map((_, i) => {
            const done = i < 1;
            const locked = i > 2;
            return (
              <div
                key={i}
                className={`flex items-center gap-3 rounded-2xl border p-3 ${
                  done ? "border-success bg-success-soft" : locked ? "border-brand-soft bg-secondary opacity-60" : "border-brand-soft bg-card"
                }`}
              >
                <div className={`flex size-10 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
                  done ? "bg-success text-success-foreground" : locked ? "bg-muted text-muted-foreground" : "bg-brand text-brand-foreground"
                }`}>
                  {locked ? <Lock className="size-4" /> : i + 1}
                </div>
                <div className="flex-1">
                  <p className="text-sm font-semibold text-foreground">第 {i + 1} 课 · 小关卡</p>
                  <p className="text-[11px] text-muted-foreground">
                    {done ? "✓ 已完成" : locked ? "完成前一关解锁" : "5 题 · 约 3 分钟"}
                  </p>
                </div>
                {!locked && <Star className="size-4 text-gold" />}
              </div>
            );
          })}
        </div>
      </section>

      {/* 底部 CTA */}
      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="mx-auto w-full max-w-[480px] border-t border-brand-soft bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
          <div className="flex gap-3">
            <button className="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-full border-2 border-brand bg-card text-sm font-bold text-brand">
              <BookOpen className="size-4" /> 查看讲义
            </button>
            <button
              disabled={!hasQuiz}
              onClick={() => navigate({ to: "/quiz/$courseId", params: { courseId: course.id } })}
              className="flex h-12 flex-[1.6] items-center justify-center gap-1.5 rounded-full bg-gold-gradient text-sm font-bold text-gold-foreground shadow-soft disabled:opacity-50"
            >
              <Play className="size-4 fill-current" /> {hasQuiz ? "开始小测" : "即将上线"}
            </button>
          </div>
          {!hasQuiz && (
            <p className="mt-2 text-center text-[10px] text-muted-foreground">
              <Clock className="mr-1 inline size-3" /> 该课程小测准备中，先看看其他课程吧
            </p>
          )}
        </div>
      </div>
    </PhoneFrame>
  );
}
