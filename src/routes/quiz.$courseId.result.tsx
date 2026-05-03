import { createFileRoute, Link, useNavigate, notFound } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { AppHeader } from "@/components/AppHeader";
import { getCourseById } from "@/lib/content-service";
import { getLatestAttempt, getCertProgress, getAgeGroupProgress } from "@/lib/progress-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import bannerCoast from "@/assets/scenes/banner-coast.jpg";
import { z } from "zod";
import {
  Check,
  Clock,
  Star,
  Shield,
  BookOpen,
  ArrowLeft,
  Search,
  Award,
  FileQuestion,
  RefreshCw,
} from "lucide-react";

const search = z.object({
  c: z.number().int().min(0).default(0),
  t: z.number().int().min(0).default(0),
  n: z.number().int().min(1).default(5),
});

export const Route = createFileRoute("/quiz/$courseId/result")({
  validateSearch: (s) => search.parse(s),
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
      <AppHeader title="结果不存在" />
      <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
        <FileQuestion className="size-16 text-muted-foreground/50" />
        <p className="mt-4 text-base font-medium text-foreground">没有找到答题记录</p>
        <p className="mt-2 text-sm text-muted-foreground">可能课程已下线或链接已失效</p>
        <Link
          to="/study"
          className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-brand px-4 py-2 text-sm font-medium text-brand-foreground"
        >
          <BookOpen className="size-4" /> 返回学习列表
        </Link>
      </div>
    </PhoneFrame>
  ),
  component: ResultPage,
});

function ResultPage() {
  const { course } = Route.useLoaderData();
  const urlSearch = Route.useSearch();
  const navigate = useNavigate();

  // R6: 使用 course.ageGroup 读取本地 attempt，避免年龄段切换后丢失数据
  let attempt = null;
  try {
    attempt = getLatestAttempt(course.id, course.ageGroup);
  } catch {
    // localStorage 损坏时忽略，使用 URL 参数
    attempt = null;
  }

  const c = attempt?.correctCount ?? urlSearch.c;
  const t = attempt?.elapsedSeconds ?? urlSearch.t;
  const n = attempt?.totalQuestions ?? urlSearch.n;
  const earnedPoints = attempt?.earnedPoints ?? c * 20;
  const reviewCount = attempt?.reviewQuestionIds?.length ?? n - c;

  // 从 attempt 读真实数据（本次答题连续答对数）
  const quizStreak = attempt?.quizStreak ?? 0;
  // 使用累计徽章总数（从 getCurrentProgress 读取）
  const totalBadgeCount = getAgeGroupProgress(course.ageGroup).earnedBadgeIds.length;

  // 获取证书进度，处理 localStorage 异常
  let certProgress = 0;
  try {
    certProgress = getCertProgress();
  } catch {
    certProgress = 0;
  }

  const rate = Math.round((c / n) * 100);
  const min = Math.floor(t / 60);
  const sec = t % 60;

  return (
    <PhoneFrame withTabBar={false}>
      {/* 头部场景 */}
      <div className="relative overflow-hidden">
        <img
          src={bannerCoast}
          alt=""
          width={1536}
          height={640}
          className="h-44 w-full object-cover"
        />
        <div className="absolute inset-0 flex items-end justify-center bg-gradient-to-b from-transparent via-transparent to-background">
          <div className="flex items-end -space-x-3 pb-2">
            <img
              src={blueIp}
              alt="蓝小秦"
              width={1024}
              height={1024}
              className="size-28 object-contain drop-shadow-xl"
            />
            <img
              src={pinkIp}
              alt="粉小漫"
              width={1024}
              height={1024}
              className="size-28 object-contain drop-shadow-xl"
            />
          </div>
        </div>
        <button
          onClick={() => navigate({ to: "/study/$courseId", params: { courseId: course.id } })}
          className="absolute left-3 top-3 flex size-9 items-center justify-center rounded-full bg-white/90 text-brand shadow-card"
        >
          <ArrowLeft className="size-5" />
        </button>
        <div className="absolute left-1/2 top-3 -translate-x-1/2 text-sm font-semibold text-brand-deep">
          交卷完成
        </div>
      </div>

      <div className="-mt-4 px-4">
        {/* 标题卡 */}
        <section className="rounded-3xl bg-card p-5 text-center shadow-card">
          <h1 className="text-xl font-extrabold text-brand-deep">⭐ 你已完成本次小测！⭐</h1>
          <p className="mt-1 text-xs text-muted-foreground">
            {course.title} 已顺利交卷，快来看看你的答题情况吧！
          </p>

          <div className="mt-4 grid grid-cols-4 gap-2 rounded-2xl bg-secondary p-3">
            <Stat icon="📋" label="答题数量" value={`${c}/${n}`} />
            <Stat icon="⏱" label="用时" value={`${min}分${sec}秒`} />
            <Stat icon="✅" label="正确率" value={`${rate}%`} />
            <Stat icon="⭐" label="获得积分" value={`+${earnedPoints}`} />
          </div>
        </section>

        {/* 概览 */}
        <section className="mt-3 rounded-2xl bg-card p-4 shadow-card">
          <h2 className="mb-3 text-sm font-bold text-foreground">📘 答题概览</h2>
          <div className="grid grid-cols-3 gap-2">
            <Pill
              color="bg-success-soft"
              icon={<Check className="size-4 text-success" />}
              label="已答对"
              value={`${c} 题`}
            />
            <Pill
              color="bg-warn-soft"
              icon={<BookOpen className="size-4 text-warn" />}
              label="待复习"
              value={`${reviewCount} 题`}
            />
            <Pill
              color="bg-brand-soft"
              icon={<Shield className="size-4 text-brand" />}
              label="连续答对"
              value={`${quizStreak} 题`}
            />
          </div>
        </section>

        {/* 收获 */}
        <section className="mt-3 rounded-2xl bg-card p-4 shadow-card">
          <h2 className="mb-3 text-sm font-bold text-foreground">🎁 本次收获</h2>
          <div className="grid grid-cols-3 gap-2">
            <Reward icon="🪙" label="成长积分" value={`+${earnedPoints}`} bg="bg-gold-soft" />
            <Reward
              icon="🛡️"
              label="学习徽章"
              value={totalBadgeCount > 0 ? `${totalBadgeCount}` : "暂无"}
              bg="bg-brand-soft"
            />
            <Reward icon="📘" label="证书进度" value={`${certProgress}%`} bg="bg-pink-soft" />
          </div>
        </section>

        {/* IP 说话 */}
        <section className="mt-3 flex items-center gap-3 rounded-2xl bg-gold-soft p-3">
          <div className="flex -space-x-2">
            <img
              src={blueIp}
              alt=""
              width={1024}
              height={1024}
              className="size-12 object-contain"
            />
            <img
              src={pinkIp}
              alt=""
              width={1024}
              height={1024}
              className="size-12 object-contain"
            />
          </div>
          <div className="flex-1 rounded-2xl rounded-bl-none bg-white/95 px-3 py-2 text-xs">
            太棒啦！点击查看结果，继续成长吧！
          </div>
        </section>
      </div>

      <div className="h-28" />

      <div className="fixed inset-x-0 bottom-0 z-30">
        <div className="mx-auto w-full max-w-[480px] border-t border-brand-soft bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
          <div className="flex gap-3">
            <Link
              to="/study/$courseId"
              params={{ courseId: course.id }}
              className="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-full border-2 border-brand bg-card text-sm font-bold text-brand"
            >
              <ArrowLeft className="size-4" /> 返回课程
            </Link>
            {reviewCount > 0 ? (
              <Link
                to="/study/$courseId"
                params={{ courseId: course.id }}
                search={{ review: true }}
                className="flex h-12 flex-1 items-center justify-center gap-1.5 rounded-full border-2 border-warn bg-warn-soft text-sm font-bold text-warn"
              >
                <RefreshCw className="size-4" /> 待复习 {reviewCount} 题
              </Link>
            ) : null}
            <Link
              to="/growth"
              className="flex h-12 flex-[1.4] items-center justify-center gap-1.5 rounded-full bg-brand-gradient text-sm font-bold text-brand-foreground shadow-soft"
            >
              <Award className="size-4" /> 查看奖励
            </Link>
          </div>
        </div>
      </div>
    </PhoneFrame>
  );
}

function Stat({ icon, label, value }: { icon: string; label: string; value: string }) {
  return (
    <div className="text-center">
      <div className="text-lg">{icon}</div>
      <p className="mt-0.5 text-[10px] text-muted-foreground">{label}</p>
      <p className="text-sm font-extrabold text-brand-deep">{value}</p>
    </div>
  );
}

function Pill({
  color,
  icon,
  label,
  value,
}: {
  color: string;
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className={`rounded-2xl ${color} p-3 text-center`}>
      <div className="flex justify-center">{icon}</div>
      <p className="mt-1 text-[10px] text-muted-foreground">{label}</p>
      <p className="text-sm font-extrabold text-foreground">{value}</p>
    </div>
  );
}

function Reward({
  icon,
  label,
  value,
  bg,
}: {
  icon: string;
  label: string;
  value: string;
  bg: string;
}) {
  return (
    <div className={`rounded-2xl ${bg} p-3 text-center`}>
      <div className="text-2xl">{icon}</div>
      <p className="mt-0.5 text-[10px] text-muted-foreground">{label}</p>
      <p className="text-sm font-extrabold text-brand-deep">{value}</p>
    </div>
  );
}
