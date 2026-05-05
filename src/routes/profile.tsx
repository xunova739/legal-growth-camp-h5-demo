import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { getAgeSegments } from "@/lib/content-service";
import { defaultProfile, getProfile, clearProfile } from "@/lib/storage";
import {
  getCurrentAgeGroup,
  setCurrentAgeGroup,
  getCurrentProgress,
  getPoints,
  getStudiedDays,
  getCertProgress,
  getEarnedBadges,
  getFavorites,
  getAllAttempts,
  type AgeGroupProgress,
} from "@/lib/progress-service";
import { getCoursesByAge, getCourseById } from "@/lib/content-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import bannerCoast from "@/assets/scenes/banner-coast.jpg";
import {
  Settings,
  Calendar,
  ChevronRight,
  BookOpen,
  Headphones,
  NotebookPen,
  GraduationCap,
  Loader2,
  AlertTriangle,
} from "lucide-react";
import { useEffect, useState } from "react";
import type { AgeGroup } from "@/lib/content-types";

export const Route = createFileRoute("/profile")({
  component: ProfilePage,
});

function ProfilePage() {
  const [p, setP] = useState(defaultProfile());
  const [ageGroup, setAgeGroup] = useState<AgeGroup>("primary");
  const [progressData, setProgressData] = useState<{
    points: number;
    studiedDays: number;
    completedCourses: number;
    completedQuizzes: number;
    avgAccuracy: number;
    certProgress: number;
    badgeCount: number;
    favoriteCount: number;
  }>({
    points: 0,
    studiedDays: 0,
    completedCourses: 0,
    completedQuizzes: 0,
    avgAccuracy: 0,
    certProgress: 0,
    badgeCount: 0,
    favoriteCount: 0,
  });
  const [showAgeSelector, setShowAgeSelector] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    try {
      const x = getProfile();
      if (x) setP(x);
      const currentAge = getCurrentAgeGroup();
      setAgeGroup(currentAge);
      updateProgressData(currentAge);
    } catch {
      // localStorage 损坏
      setHasError(true);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const updateProgressData = (age: AgeGroup) => {
    try {
      const progress = getCurrentProgress();
      const courses = getCoursesByAge(age);

      // 计算完成的课程数
      const completedCourses = Object.values(progress.courseProgress).filter(
        (cp) => cp.status === "completed",
      ).length;

      // 计算完成的小测数和平均正确率
      const allAttempts: { correct: number; total: number }[] = [];
      courses.forEach((course) => {
        const attempts = getAllAttempts(course.id, age);
        if (attempts.length > 0) {
          attempts.forEach((a) => {
            allAttempts.push({ correct: a.correctCount, total: a.totalQuestions });
          });
        }
      });

      const completedQuizzes = allAttempts.length;
      const totalCorrect = allAttempts.reduce((sum, a) => sum + a.correct, 0);
      const totalQuestions = allAttempts.reduce((sum, a) => sum + a.total, 0);
      const avgAccuracy =
        totalQuestions > 0 ? Math.round((totalCorrect / totalQuestions) * 100) : 0;

      setProgressData({
        points: getPoints(age),
        studiedDays: getStudiedDays(age),
        completedCourses,
        completedQuizzes,
        avgAccuracy,
        certProgress: getCertProgress(age),
        badgeCount: getEarnedBadges(age).length,
        favoriteCount: getFavorites().length,
      });
    } catch {
      setHasError(true);
    }
  };

  const handleAgeChange = (newAge: AgeGroup) => {
    setAgeGroup(newAge);
    setCurrentAgeGroup(newAge);
    updateProgressData(newAge);
    setShowAgeSelector(false);
  };

  const ageLabel = getAgeSegments().find((g) => g.id === ageGroup)?.title ?? "小学生";

  // 加载态
  if (isLoading) {
    return (
      <PhoneFrame>
        <div className="flex flex-col items-center justify-center min-h-[60vh]">
          <Loader2 className="size-8 animate-spin text-brand" />
          <p className="mt-3 text-sm text-muted-foreground">正在加载个人数据...</p>
        </div>
        <TabBar />
      </PhoneFrame>
    );
  }

  // 异常态
  if (hasError) {
    return (
      <PhoneFrame>
        <div className="flex flex-col items-center justify-center min-h-[60vh] px-6 text-center">
          <AlertTriangle className="size-12 text-muted-foreground/50" />
          <p className="mt-4 text-base font-medium text-foreground">数据加载遇到问题</p>
          <p className="mt-2 text-sm text-muted-foreground">
            本地数据可能已损坏，请尝试清除数据重新开始
          </p>
          <button
            onClick={() => {
              clearProfile();
              localStorage.removeItem("fzcyy.progress.v2");
              navigate({ to: "/welcome" });
            }}
            className="mt-6 rounded-full bg-brand px-4 py-2 text-sm font-medium text-brand-foreground"
          >
            清除并重新开始
          </button>
        </div>
        <TabBar />
      </PhoneFrame>
    );
  }

  return (
    <PhoneFrame>
      {/* 顶部 hero */}
      <header className="relative overflow-hidden bg-brand-gradient pb-6 text-brand-foreground">
        <img
          src={bannerCoast}
          alt=""
          width={1536}
          height={640}
          className="absolute inset-0 h-full w-full object-cover opacity-40"
        />
        <div className="relative px-4 pt-4">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="flex size-14 items-center justify-center rounded-full bg-white text-2xl">
                👦
              </div>
              <div>
                <p className="text-base font-bold">{p.nickname}</p>
                <span className="mt-0.5 inline-block rounded-full bg-gold-gradient px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                  ⭐ Lv.{p.level}
                </span>
              </div>
            </div>
            <button
              onClick={() => setShowAgeSelector(!showAgeSelector)}
              className="flex items-center gap-1 rounded-full bg-white/20 px-3 py-1.5 text-xs"
            >
              <Settings className="size-3.5" /> 设置
            </button>
          </div>

          {/* 年龄段选择器 */}
          {showAgeSelector && (
            <div className="mt-3 rounded-2xl bg-white/95 p-3 shadow-card">
              <p className="mb-2 text-xs font-semibold text-foreground">切换身份</p>
              <div className="grid grid-cols-4 gap-2">
                {getAgeSegments().map((g) => (
                  <button
                    key={g.id}
                    onClick={() => handleAgeChange(g.id)}
                    className={`rounded-xl p-2 text-center transition ${
                      g.id === ageGroup
                        ? "bg-brand text-brand-foreground"
                        : "bg-brand-soft text-brand hover:bg-brand/20"
                    }`}
                  >
                    <div className="text-lg">{g.emoji}</div>
                    <p className="text-[10px] font-medium">{g.title}</p>
                  </button>
                ))}
              </div>
              <p className="mt-2 text-[10px] text-muted-foreground text-center">
                切换身份后，各身份的学习进度独立保存
              </p>
            </div>
          )}

          <div className="mt-4 flex items-end justify-between">
            <div>
              <div className="inline-flex items-center gap-1 rounded-full bg-white/20 px-3 py-1 text-xs">
                <Calendar className="size-3.5" /> 签到已完成
              </div>
              <h2 className="mt-3 text-lg font-extrabold">🌟 我的法治成长 🌟</h2>
              <p className="mt-1 text-[11px] text-white/85">记录成长，见证每一次进步</p>
            </div>
            <div className="flex items-end -space-x-2">
              <img
                src={blueIp}
                alt=""
                width={1024}
                height={1024}
                className="size-20 object-contain drop-shadow"
              />
              <img
                src={pinkIp}
                alt=""
                width={1024}
                height={1024}
                className="size-20 object-contain drop-shadow"
              />
            </div>
          </div>

          <div className="mt-3 grid grid-cols-4 gap-2 rounded-2xl bg-white/95 p-3 text-foreground">
            <Stat label="身份" value={ageLabel} />
            <Stat label="连续学习" value={`${progressData.studiedDays}天`} />
            <Stat label="总积分" value={`${progressData.points}`} />
            <Stat label="累计完成" value={`${progressData.completedCourses}课`} />
          </div>
        </div>
      </header>

      {/* 入口区 */}
      <section className="grid grid-cols-4 gap-3 px-4 pt-5">
        {[
          { emoji: "📜", label: "我的证书", count: `${progressData.certProgress}/5` },
          { emoji: "🛡️", label: "我的徽章", count: `${progressData.badgeCount}` },
          { emoji: "📁", label: "收藏课程", count: `${progressData.favoriteCount}` },
          { emoji: "🕒", label: "学习记录", count: "" },
        ].map((q) => (
          <button key={q.label} className="flex flex-col items-center gap-2">
            <div className="flex size-14 items-center justify-center rounded-2xl bg-brand-soft text-2xl shadow-card">
              {q.emoji}
              {q.count && (
                <span className="absolute -top-1 -right-1 rounded-full bg-pink px-1.5 py-0.5 text-[9px] font-bold text-pink-foreground">
                  {q.count}
                </span>
              )}
            </div>
            <span className="text-[11px] font-medium text-foreground">{q.label}</span>
          </button>
        ))}
      </section>

      {/* 我的数据 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">📊 我的数据</h2>
        <div className="grid grid-cols-4 gap-2 rounded-2xl bg-card p-3 shadow-card">
          <DataStat
            icon="📅"
            label="学习天数"
            value={`${progressData.studiedDays}`}
            unit="天"
            sub="累计"
          />
          <DataStat
            icon="📘"
            label="已学课程"
            value={`${progressData.completedCourses}`}
            unit="课"
            sub="已完成"
          />
          <DataStat
            icon="📝"
            label="完成小测"
            value={`${progressData.completedQuizzes}`}
            unit="次"
            sub="累计"
          />
          <DataStat
            icon="✅"
            label="正确率"
            value={`${progressData.avgAccuracy}%`}
            sub="平均正确率"
          />
        </div>
      </section>

      {/* 更多服务 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">💙 更多服务</h2>
        <div className="space-y-2">
          <ServiceItem
            icon={<NotebookPen className="size-4" />}
            title="错题本"
            desc="查看错题与解析"
          />
          <ServiceItem
            icon={<BookOpen className="size-4" />}
            title="成长手册"
            desc="记录点滴，留下足迹"
          />
          <ServiceItem
            icon={<Headphones className="size-4" />}
            title="帮助与设置"
            desc="使用帮助与账号设置"
          />
          <ServiceItem
            icon={<GraduationCap className="size-4" />}
            title="老师入口"
            desc="即将上线"
            soon
          />
        </div>
      </section>

      <section className="mx-4 mt-5">
        <button
          onClick={() => {
            clearProfile();
            navigate({ to: "/welcome" });
          }}
          className="h-10 w-full rounded-full border-2 border-brand-soft bg-card text-xs font-medium text-muted-foreground"
        >
          重新选择身份
        </button>
      </section>

      <TabBar />
    </PhoneFrame>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-center">
      <p className="text-sm font-extrabold text-brand-deep">{value}</p>
      <p className="mt-0.5 text-[10px] text-muted-foreground">{label}</p>
    </div>
  );
}

function DataStat({
  icon,
  label,
  value,
  unit,
  sub,
}: {
  icon: string;
  label: string;
  value: string;
  unit?: string;
  sub?: string;
}) {
  return (
    <div className="text-center">
      <div className="text-base">{icon}</div>
      <p className="text-[10px] text-muted-foreground">{label}</p>
      <p className="text-sm font-extrabold text-brand-deep">
        {value}
        {unit && (
          <span className="ml-0.5 text-[10px] font-normal text-muted-foreground">{unit}</span>
        )}
      </p>
      {sub && <p className="text-[9px] text-muted-foreground">{sub}</p>}
    </div>
  );
}

function ServiceItem({
  icon,
  title,
  desc,
  soon,
}: {
  icon: React.ReactNode;
  title: string;
  desc: string;
  soon?: boolean;
}) {
  return (
    <div className="flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card">
      <div className="flex size-10 items-center justify-center rounded-xl bg-brand-soft text-brand">
        {icon}
      </div>
      <div className="flex-1">
        <div className="flex items-center gap-2">
          <p className="text-sm font-semibold text-foreground">{title}</p>
          {soon && (
            <span className="rounded-full bg-gold-soft px-1.5 py-0.5 text-[10px] font-medium text-gold-foreground">
              即将上线
            </span>
          )}
        </div>
        <p className="text-[11px] text-muted-foreground">{desc}</p>
      </div>
      <ChevronRight className="size-4 text-muted-foreground" />
    </div>
  );
}
