import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { getBadges, computeUnlockedBadges, computeAccuracyRate } from "@/lib/content-service";
import {
  getCurrentProgress,
  getEarnedBadges,
  getAllAttempts,
  getCurrentAgeGroup,
  awardRewards,
} from "@/lib/progress-service";
import type { Badge } from "@/lib/content-types";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import bannerCoast from "@/assets/scenes/banner-coast.jpg";
import { ChevronRight, Loader2, AlertTriangle } from "lucide-react";
import { useEffect, useState, useMemo } from "react";

export const Route = createFileRoute("/growth")({
  component: GrowthPage,
});

const STAGES = [
  { id: "s1", name: "法律新芽", emoji: "🌱", status: "done" as const },
  { id: "s2", name: "成长卫士", emoji: "🛡️", status: "doing" as const },
  { id: "s3", name: "法治达人", emoji: "📖", status: "lock" as const },
  { id: "s4", name: "荣誉小先锋", emoji: "🏆", status: "lock" as const },
];

function GrowthPage() {
  // 默认值防止 localStorage 损坏时白屏
  const [nickname, setNickname] = useState("学习者");
  const [level, setLevel] = useState(1);
  const [points, setPoints] = useState(0);
  const [streak, setStreak] = useState(0);
  const [studiedDays, setStudiedDays] = useState(0);
  const [certProgress, setCertProgress] = useState(0);
  const [earnedBadgeIds, setEarnedBadgeIds] = useState<string[]>([]);
  const [accuracyRate, setAccuracyRate] = useState(0);
  const [completedCourseIds, setCompletedCourseIds] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);

  const allBadges = getBadges();

  useEffect(() => {
    try {
      const progress = getCurrentProgress();
      setPoints(progress.points);
      setStreak(progress.streak);
      setStudiedDays(progress.studiedDays);
      setCertProgress(progress.certProgress);

      // 计算已完成课程
      const completed = Object.entries(progress.courseProgress)
        .filter(([_, cp]) => cp.status === "completed")
        .map(([courseId]) => courseId);
      setCompletedCourseIds(completed);

      // 计算已获得的勋章（包括手动获得 + 自动解锁）
      const manualEarned = getEarnedBadges();
      const autoUnlocked = computeUnlockedBadges(
        completed,
        progress.points,
        progress.streak,
        accuracyRate,
      );
      const allEarned = [...new Set([...manualEarned, ...autoUnlocked])];
      setEarnedBadgeIds(allEarned);

      // 如果有新解锁的勋章，自动授予
      const newBadges = autoUnlocked.filter((id) => !manualEarned.includes(id));
      if (newBadges.length > 0) {
        awardRewards(0, newBadges);
      }

      // 计算总正确率
      const ageGroup = getCurrentAgeGroup();
      let totalCorrect = 0;
      let totalQuestions = 0;
      for (const attempts of Object.values(progress.quizAttempts)) {
        for (const attempt of attempts) {
          totalCorrect += attempt.correctCount;
          totalQuestions += attempt.totalQuestions;
        }
      }
      setAccuracyRate(computeAccuracyRate(totalCorrect, totalQuestions));

      // 计算等级（基于积分）
      setLevel(Math.floor(progress.points / 100) + 1);

      // 从旧版 storage 获取昵称（兼容）
      try {
        const raw = localStorage.getItem("fzcyy.profile.v1");
        if (raw) {
          const old = JSON.parse(raw);
          if (old.nickname) setNickname(old.nickname);
        }
      } catch {
        // 忽略旧版 storage 损坏
      }
    } catch {
      // localStorage 损坏，使用默认值
      setHasError(true);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // 徽章数量
  const badgeCount = earnedBadgeIds.length;

  // 加载态
  if (isLoading) {
    return (
      <PhoneFrame>
        <div className="flex flex-col items-center justify-center min-h-[60vh]">
          <Loader2 className="size-8 animate-spin text-brand" />
          <p className="mt-3 text-sm text-muted-foreground">正在加载成长数据...</p>
        </div>
        <TabBar />
      </PhoneFrame>
    );
  }

  // 异常态（localStorage 损坏）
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
              localStorage.removeItem("fzcyy.progress.v2");
              localStorage.removeItem("fzcyy.profile.v1");
              window.location.reload();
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
      {/* 头部 */}
      <header className="bg-brand-gradient px-4 pt-4 pb-2 text-brand-foreground">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-full bg-white/95 text-xl">
              👦
            </div>
            <div>
              <p className="text-sm font-bold">下午好，{nickname}！</p>
              <span className="mt-0.5 inline-block rounded-full bg-gold-gradient px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                ⭐ Lv.{level}
              </span>
            </div>
          </div>
          <span className="rounded-full bg-white/20 px-2.5 py-1 text-[11px]">
            已连续签到 {streak} 天
          </span>
        </div>
      </header>

      {/* Hero 卡 */}
      <section className="relative mx-4 mt-3 overflow-hidden rounded-3xl shadow-card">
        <img
          src={bannerCoast}
          alt=""
          width={1536}
          height={640}
          className="h-40 w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-brand/40 via-brand/10 to-transparent" />
        <div className="absolute inset-0 flex items-center justify-between p-4">
          <div className="text-brand-foreground">
            <h2 className="text-lg font-extrabold">我的成长之旅</h2>
            <p className="mt-0.5 text-[11px] text-white/90">点亮法治知识，记录每一次进步</p>
            <button className="mt-2 inline-flex items-center gap-1 rounded-full bg-gold-gradient px-3 py-1.5 text-[11px] font-bold text-gold-foreground shadow-soft">
              查看成长档案 <ChevronRight className="size-3" />
            </button>
          </div>
          <div className="flex -space-x-2">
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
      </section>

      {/* 成长档案 */}
      <section className="px-4 pt-4">
        <h2 className="mb-2 flex items-center gap-1.5 text-sm font-bold text-foreground">
          📋 成长档案
        </h2>
        <div className="grid grid-cols-4 gap-2 rounded-2xl bg-card p-3 shadow-card">
          <Stat label="学习天数" value={`${studiedDays}`} unit="天" sub="坚持学习" />
          <Stat label="累计积分" value={`${points}`} sub="积分" />
          <Stat label="已获徽章" value={`${badgeCount}`} unit="枚" sub="查看全部 ›" />
          <Stat label="证书进度" value={`${certProgress}/5`} sub="继续加油" />
        </div>
      </section>

      {/* 成长进阶 */}
      <section className="px-4 pt-4">
        <h2 className="mb-3 flex items-center gap-1.5 text-sm font-bold text-foreground">
          ⭐ 成长进阶
        </h2>
        <div className="rounded-2xl bg-card p-4 shadow-card">
          <div className="flex items-center justify-between">
            {STAGES.map((s, i) => (
              <div key={s.id} className="flex flex-1 flex-col items-center">
                <div
                  className={`flex size-12 items-center justify-center rounded-2xl text-2xl ${
                    s.status === "done"
                      ? "bg-success-soft"
                      : s.status === "doing"
                        ? "bg-brand-soft ring-4 ring-brand/30"
                        : "bg-secondary opacity-60"
                  }`}
                >
                  {s.emoji}
                </div>
                <p className="mt-1.5 text-[11px] font-medium text-foreground">{s.name}</p>
                <span
                  className={`mt-0.5 rounded-full px-1.5 py-0.5 text-[9px] ${
                    s.status === "done"
                      ? "bg-success-soft text-success"
                      : s.status === "doing"
                        ? "bg-brand-soft text-brand"
                        : "bg-secondary text-muted-foreground"
                  }`}
                >
                  {s.status === "done" ? "已完成" : s.status === "doing" ? "进行中" : "未解锁"}
                </span>
                {i < STAGES.length - 1 && <div className="absolute" />}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 我的徽章 */}
      <section className="px-4 pt-4">
        <h2 className="mb-3 flex items-center gap-1.5 text-sm font-bold text-foreground">
          🏅 我的徽章
        </h2>
        <div className="grid grid-cols-4 gap-3">
          {allBadges.map((b) => {
            const isEarned = earnedBadgeIds.includes(b.id);
            return (
              <div
                key={b.id}
                className={`flex flex-col items-center rounded-2xl border p-2 ${
                  isEarned
                    ? "border-gold/40 bg-gold-soft/40"
                    : "border-brand-soft bg-secondary opacity-50"
                }`}
              >
                <div className="text-3xl">{isEarned ? b.emoji : "🔒"}</div>
                <p className="mt-1 text-[10px] font-medium text-foreground text-center">{b.name}</p>
                {!isEarned && b.unlockCondition && (
                  <p className="mt-0.5 text-[9px] text-muted-foreground text-center">
                    {b.unlockCondition}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* 我的装扮入口 */}
      <section className="px-4 pt-4">
        <h2 className="mb-3 flex items-center gap-1.5 text-sm font-bold text-foreground">
          👕 我的装扮
        </h2>
        <Link
          to="/outfit"
          className="flex items-center justify-between rounded-2xl bg-card p-4 shadow-card"
        >
          <div className="flex items-center gap-3">
            <div className="flex -space-x-1">
              <img
                src={blueIp}
                alt=""
                width={1024}
                height={1024}
                className="size-12 object-contain drop-shadow"
              />
              <img
                src={pinkIp}
                alt=""
                width={1024}
                height={1024}
                className="size-12 object-contain drop-shadow"
              />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">蓝小秦 & 粉小漫</p>
              <p className="text-[11px] text-muted-foreground">查看装扮收集进度</p>
            </div>
          </div>
          <ChevronRight className="size-5 text-muted-foreground" />
        </Link>
      </section>

      {/* 本周成长 */}
      <section className="mx-4 mt-4 rounded-2xl bg-card p-4 shadow-card">
        <h2 className="mb-2 flex items-center justify-between text-sm font-bold text-foreground">
          <span>📊 本周成长</span>
          <span className="text-[10px] font-normal text-muted-foreground">每周一 00:00 重置</span>
        </h2>
        <p className="text-xs text-muted-foreground">本周目标：学习 8 课</p>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-secondary">
          <div className="h-full rounded-full bg-success" style={{ width: "75%" }} />
        </div>
        <p className="mt-1 text-right text-[11px] font-bold text-success">6/8</p>
      </section>

      <TabBar />
    </PhoneFrame>
  );
}

function Stat({
  label,
  value,
  unit,
  sub,
}: {
  label: string;
  value: string;
  unit?: string;
  sub?: string;
}) {
  return (
    <div className="text-center">
      <p className="text-[10px] text-muted-foreground">{label}</p>
      <p className="mt-0.5 text-base font-extrabold text-brand-deep">
        {value}
        {unit && (
          <span className="ml-0.5 text-[10px] font-normal text-muted-foreground">{unit}</span>
        )}
      </p>
      {sub && <p className="text-[9px] text-muted-foreground">{sub}</p>}
    </div>
  );
}
