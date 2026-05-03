import { createFileRoute, Link, Outlet, useRouterState } from "@tanstack/react-router";
import { useState, useMemo } from "react";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import {
  getCourseLessons,
  getCourseDuration,
  getCourseTag,
  getCoursesByAge,
  getThemesByAge,
  getQuestionsByCourseId,
} from "@/lib/content-service";
import { getCurrentAgeGroup, getCourseProgress } from "@/lib/progress-service";
import type { Course, Theme } from "@/lib/content-types";
import { Search, Clock, BookOpen, Trophy, Play, CheckCircle2, Hourglass } from "lucide-react";

export const Route = createFileRoute("/study")({
  component: StudyPage,
});

function StudyPage() {
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  if (pathname !== "/study") {
    return <Outlet />;
  }

  return <StudyListPage />;
}

function StudyListPage() {
  const [activeTheme, setActiveTheme] = useState<string>("全部");
  const currentAge = getCurrentAgeGroup();
  const themes = getThemesByAge(currentAge);
  const courses = getCoursesByAge(currentAge);

  const themeTabs = useMemo(() => {
    const tabs = ["全部"];
    themes.forEach((t) => tabs.push(t.title));
    return tabs;
  }, [themes]);

  const filteredCourses = useMemo(() => {
    if (activeTheme === "全部") return courses;
    const theme = themes.find((t) => t.title === activeTheme);
    if (!theme) return courses;
    return courses.filter((c) => c.themeId === theme.id);
  }, [courses, themes, activeTheme]);

  const getCourseStatus = (
    course: Course,
  ): {
    status: "not_started" | "in_progress" | "completed" | "coming_soon";
    text: string;
    progress: number;
  } => {
    const hasQuiz = getQuestionsByCourseId(course.id).length > 0 || course.quizConfig;
    if (!hasQuiz) {
      return { status: "coming_soon", text: "即将上线", progress: 0 };
    }
    const progress = getCourseProgress(course.id);
    if (!progress) {
      return { status: "not_started", text: "未开始", progress: 0 };
    }
    if (progress.status === "completed") {
      return { status: "completed", text: "已完成", progress: 100 };
    }
    return { status: "in_progress", text: "学习中", progress: progress.progressPercent };
  };

  const AGE_GROUP_LABELS: Record<string, string> = {
    primary: "小学生",
    junior: "初中生",
    senior: "高中生",
    college: "大学生",
  };

  const ageGroupLabel = AGE_GROUP_LABELS[currentAge] ?? "";

  return (
    <PhoneFrame>
      <header className="bg-brand-gradient px-4 pt-5 pb-6 text-brand-foreground">
        <h1 className="text-xl font-extrabold">普法学习</h1>
        <p className="mt-1 text-xs text-white/85">{ageGroupLabel}精选课程，跟着小秦小漫一起学</p>
        <div className="mt-3 flex items-center gap-2 rounded-full bg-white/95 px-4 py-2.5 text-sm text-muted-foreground">
          <Search className="size-4" />
          <span>搜索课程，例如 校园安全</span>
        </div>
      </header>

      <div className="sticky top-0 z-20 -mt-3 bg-background pt-3">
        <div className="no-scrollbar flex gap-2 overflow-x-auto px-4 pb-2">
          {themeTabs.map((t, i) => (
            <button
              key={t}
              onClick={() => setActiveTheme(t)}
              className={`shrink-0 rounded-full px-4 py-1.5 text-xs font-medium transition-colors ${
                activeTheme === t
                  ? "bg-brand text-brand-foreground shadow-soft"
                  : "bg-brand-soft text-brand"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <section className="space-y-3 px-4 pt-2 pb-20">
        {filteredCourses.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">该分类下暂无课程</div>
        ) : (
          filteredCourses.map((course) => {
            const statusInfo = getCourseStatus(course);
            const theme = themes.find((t) => t.id === course.themeId);
            const hasQuiz = statusInfo.status !== "coming_soon";

            return (
              <Link
                key={course.id}
                to="/study/$courseId"
                params={{ courseId: course.id }}
                className="block overflow-hidden rounded-2xl border border-brand-soft bg-card shadow-card active:scale-[0.99]"
              >
                <div className="flex">
                  <div
                    className={`flex w-24 shrink-0 items-center justify-center text-5xl ${colorBg(course.color ?? "blue")}`}
                  >
                    {course.emoji ?? "📚"}
                  </div>
                  <div className="flex-1 p-3">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-bold text-foreground">{course.title}</h3>
                      {getCourseTag(course) && (
                        <span className="rounded-full bg-pink-soft px-1.5 py-0.5 text-[10px] text-pink-foreground">
                          {getCourseTag(course)}
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">{course.subtitle}</p>

                    <div className="mt-1.5 flex items-center gap-2 text-[10px] text-muted-foreground">
                      <span className="rounded-full bg-muted px-1.5 py-0.5">
                        {theme?.title ?? AGE_GROUP_LABELS[course.ageGroup] ?? course.ageGroup}
                      </span>
                      <span className="flex items-center gap-1">
                        <BookOpen className="size-3" />
                        {getCourseLessons(course)} 题
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="size-3" />
                        {getCourseDuration(course)}
                      </span>
                    </div>

                    <div className="mt-2 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        {statusInfo.status === "completed" && (
                          <div className="flex items-center gap-1 text-[11px] text-success">
                            <CheckCircle2 className="size-3.5" />
                            <span>{statusInfo.text}</span>
                          </div>
                        )}
                        {statusInfo.status === "in_progress" && (
                          <div className="flex items-center gap-1.5">
                            <div className="h-1.5 w-16 rounded-full bg-muted overflow-hidden">
                              <div
                                className="h-full bg-brand rounded-full transition-all"
                                style={{ width: `${statusInfo.progress}%` }}
                              />
                            </div>
                            <span className="text-[11px] text-muted-foreground">
                              {statusInfo.progress}%
                            </span>
                          </div>
                        )}
                        {statusInfo.status === "not_started" && (
                          <div className="flex items-center gap-1 text-[11px] text-muted-foreground">
                            <Play className="size-3.5" />
                            <span>{statusInfo.text}</span>
                          </div>
                        )}
                        {statusInfo.status === "coming_soon" && (
                          <div className="flex items-center gap-1 text-[11px] text-muted-foreground">
                            <Hourglass className="size-3.5" />
                            <span>{statusInfo.text}</span>
                          </div>
                        )}
                      </div>

                      <div className="flex items-center gap-1.5">
                        {hasQuiz && (
                          <span className="flex items-center gap-0.5 rounded-full bg-success-soft px-1.5 py-0.5 text-[10px] text-success">
                            <Trophy className="size-3" />
                            小测
                          </span>
                        )}
                        <span className="rounded-full bg-brand-soft px-2 py-0.5 text-[10px] font-medium text-brand">
                          {course.difficulty}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </Link>
            );
          })
        )}
      </section>

      <TabBar />
    </PhoneFrame>
  );
}

function colorBg(c: string) {
  return (
    {
      blue: "bg-brand-soft",
      pink: "bg-pink-soft",
      gold: "bg-gold-soft",
      green: "bg-success-soft",
    }[c] ?? "bg-brand-soft"
  );
}
