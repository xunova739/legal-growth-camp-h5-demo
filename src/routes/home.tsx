import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import {
  getCourseLessons,
  getCourseDuration,
  getCourseTag,
  getCoursesByAge,
  getCourseById,
} from "@/lib/content-service";
import {
  getCurrentAgeGroup,
  getStreak,
  getPoints,
  getEarnedBadges,
  getCertProgress,
  getCurrentProgress,
} from "@/lib/progress-service";
import { getProfile, defaultProfile } from "@/lib/storage";
import type { AgeGroup } from "@/lib/content-types";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import bannerCoast from "@/assets/scenes/banner-coast.jpg";
import { Calendar, Flame, Star, ChevronRight, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

export const Route = createFileRoute("/home")({
  component: HomePage,
});

function HomePage() {
  const [p, setP] = useState(defaultProfile());
  const [ageGroup, setAgeGroup] = useState<AgeGroup>("primary");
  const [progressData, setProgressData] = useState({
    streak: 0,
    points: 0,
    badgeCount: 0,
    certProgress: 0,
  });

  useEffect(() => {
    const x = getProfile();
    if (x) setP(x);
    // 从 progress-service 获取当前年龄段和进度数据
    const currentAge = getCurrentAgeGroup();
    setAgeGroup(currentAge);
    setProgressData({
      streak: getStreak(currentAge),
      points: getPoints(currentAge),
      badgeCount: getEarnedBadges(currentAge).length,
      certProgress: getCertProgress(currentAge),
    });
  }, []);

  // 获取当前年龄段的推荐课程
  const recommendedCourses = getCoursesByAge(ageGroup).slice(0, 3);

  // 查找当前年龄段最新的进行中课程，如果没有则返回第一个推荐课程
  const currentProgress = getCurrentProgress();
  const inProgressCourses = Object.entries(currentProgress.courseProgress)
    .filter(([_, progress]) => progress.status === "in_progress")
    .sort((a, b) => (b[1].lastAccessedAt ?? "").localeCompare(a[1].lastAccessedAt ?? ""));
  const continueCourseId = inProgressCourses[0]?.[0] ?? recommendedCourses[0]?.id;
  const continueCourse = continueCourseId ? getCourseById(continueCourseId) : null;

  return (
    <PhoneFrame>
      {/* 顶部蓝色海岸渐变 */}
      <div className="relative overflow-hidden bg-brand-gradient pb-6 text-brand-foreground">
        <img
          src={bannerCoast}
          alt=""
          width={1536}
          height={640}
          loading="lazy"
          className="absolute inset-0 h-full w-full object-cover opacity-40"
        />
        <div className="relative px-4 pt-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex size-11 items-center justify-center rounded-full bg-white/90 text-2xl">
                👦
              </div>
              <div>
                <p className="text-sm font-semibold">下午好，{p.nickname}！</p>
                <span className="mt-0.5 inline-flex items-center gap-1 rounded-full bg-gold-gradient px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                  <Star className="size-3 fill-current" /> Lv.{p.level}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-1.5 text-xs">
              <Calendar className="size-3.5" />
              已连续签到 <span className="font-bold text-warn-soft">{progressData.streak}</span> 天
            </div>
          </div>

          {/* IP Hero 卡片 */}
          <div className="mt-5 flex items-end justify-between">
            <div className="pb-2">
              <h2 className="text-2xl font-extrabold leading-tight">我的成长之旅</h2>
              <p className="mt-1 text-xs text-white/85">点亮法治知识，记录每一次进步</p>
              <button className="mt-3 inline-flex items-center gap-1 rounded-full bg-gold-gradient px-4 py-2 text-xs font-bold text-gold-foreground shadow-soft">
                查看成长档案 <ChevronRight className="size-3.5" />
              </button>
            </div>
            <div className="flex items-end -space-x-2">
              <img
                src={blueIp}
                alt="蓝小秦"
                width={1024}
                height={1024}
                className="size-24 object-contain drop-shadow-lg"
              />
              <img
                src={pinkIp}
                alt="粉小漫"
                width={1024}
                height={1024}
                loading="lazy"
                className="size-24 object-contain drop-shadow-lg"
              />
            </div>
          </div>
        </div>
      </div>

      {/* 数据条 */}
      <section className="px-4 -mt-4">
        <div className="grid grid-cols-4 gap-2 rounded-2xl bg-card p-3 shadow-card">
          <Stat label="学习天数" value={`${progressData.streak}`} unit="天" />
          <Stat label="累计积分" value={`${progressData.points}`} />
          <Stat label="徽章" value={`${progressData.badgeCount}`} unit="枚" />
          <Stat label="证书" value={`${progressData.certProgress}/5`} />
        </div>
      </section>

      {/* 核心入口 */}
      <section className="px-4 pt-5">
        <div className="grid grid-cols-4 gap-3">
          {[
            { emoji: "📘", label: "学习", to: "/study" as const, color: "bg-brand-soft" },
            { emoji: "🎯", label: "挑战", to: "/challenge" as const, color: "bg-pink-soft" },
            { emoji: "🛡️", label: "勋章", to: "/growth" as const, color: "bg-gold-soft" },
            { emoji: "📊", label: "成长", to: "/growth" as const, color: "bg-success-soft" },
          ].map((q) => (
            <Link key={q.label} to={q.to} className="flex flex-col items-center gap-2">
              <div
                className={`flex size-14 items-center justify-center rounded-2xl text-2xl shadow-card ${q.color}`}
              >
                {q.emoji}
              </div>
              <span className="text-xs font-medium text-foreground">{q.label}</span>
            </Link>
          ))}
        </div>
      </section>

      {/* 继续学习 */}
      {continueCourse && (
        <section className="px-4 pt-5">
          <SectionTitle icon={<Flame className="size-4" />} title="继续学习" />
          <Link
            to="/study/$courseId"
            params={{ courseId: continueCourse.id }}
            className="mt-3 flex items-center gap-3 rounded-2xl border-2 border-brand bg-brand-soft p-3 shadow-card active:scale-[0.99]"
          >
            <div
              className={`flex size-14 items-center justify-center rounded-xl text-3xl ${colorBg(continueCourse.color ?? "blue")}`}
            >
              {continueCourse.emoji}
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-foreground">{continueCourse.title}</h3>
                {getCourseTag(continueCourse) && (
                  <span className="rounded-full bg-pink-soft px-1.5 py-0.5 text-[10px] text-pink-foreground">
                    {getCourseTag(continueCourse)}
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-xs text-muted-foreground">{continueCourse.subtitle}</p>
              <div className="mt-1.5 flex items-center gap-3 text-[11px] text-muted-foreground">
                <span>📚 {getCourseLessons(continueCourse)} 课</span>
                <span>⏱ {getCourseDuration(continueCourse)}</span>
                <span className="text-brand">{continueCourse.difficulty}</span>
              </div>
            </div>
            <ChevronRight className="size-4 text-muted-foreground" />
          </Link>
        </section>
      )}

      {/* 推荐课程 */}
      <section className="px-4 pt-6">
        <SectionTitle icon={<Sparkles className="size-4" />} title="今日推荐" more="查看全部" />
        <div className="mt-3 space-y-3">
          {recommendedCourses.map((course) => (
            <Link
              key={course.id}
              to="/study/$courseId"
              params={{ courseId: course.id }}
              className="flex items-center gap-3 rounded-2xl border border-brand-soft bg-card p-3 shadow-card active:scale-[0.99]"
            >
              <div
                className={`flex size-14 items-center justify-center rounded-xl text-3xl ${colorBg(course.color ?? "blue")}`}
              >
                {course.emoji}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-foreground">{course.title}</h3>
                  {getCourseTag(course) && (
                    <span className="rounded-full bg-pink-soft px-1.5 py-0.5 text-[10px] text-pink-foreground">
                      {getCourseTag(course)}
                    </span>
                  )}
                </div>
                <p className="mt-0.5 text-xs text-muted-foreground">{course.subtitle}</p>
                <div className="mt-1.5 flex items-center gap-3 text-[11px] text-muted-foreground">
                  <span>📚 {getCourseLessons(course)} 课</span>
                  <span>⏱ {getCourseDuration(course)}</span>
                  <span className="text-brand">{course.difficulty}</span>
                </div>
              </div>
              <ChevronRight className="size-4 text-muted-foreground" />
            </Link>
          ))}
        </div>
      </section>

      {/* 鼓励条 */}
      <section className="mx-4 mt-6 flex items-center gap-3 rounded-2xl bg-gold-soft p-3">
        <div className="text-2xl">🔥</div>
        <div className="flex-1">
          <p className="text-xs font-bold text-foreground">坚持就是胜利</p>
          <p className="text-[11px] text-muted-foreground">再学 2 课就能解锁「成长卫士」勋章</p>
        </div>
        <Flame className="size-5 text-warn" />
      </section>

      <TabBar />
    </PhoneFrame>
  );
}

function Stat({ label, value, unit }: { label: string; value: string; unit?: string }) {
  return (
    <div className="text-center">
      <p className="text-base font-extrabold text-brand-deep">
        {value}
        {unit && (
          <span className="ml-0.5 text-[10px] font-normal text-muted-foreground">{unit}</span>
        )}
      </p>
      <p className="mt-0.5 text-[10px] text-muted-foreground">{label}</p>
    </div>
  );
}

function SectionTitle({
  icon,
  title,
  more,
}: {
  icon: React.ReactNode;
  title: string;
  more?: string;
}) {
  return (
    <div className="flex items-center justify-between">
      <h2 className="flex items-center gap-1.5 text-base font-bold text-foreground">
        <span className="text-brand">{icon}</span> {title}
      </h2>
      {more && <span className="text-xs text-muted-foreground">{more} ›</span>}
    </div>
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
