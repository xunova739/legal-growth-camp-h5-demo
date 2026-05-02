import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { CHALLENGES, COURSES } from "@/lib/mock-data";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import { Trophy, Lock, Sparkles } from "lucide-react";

export const Route = createFileRoute("/challenge")({
  component: ChallengePage,
});

function ChallengePage() {
  return (
    <PhoneFrame>
      <header className="relative overflow-hidden bg-brand-gradient px-4 pb-8 pt-5 text-brand-foreground">
        <h1 className="text-xl font-extrabold">挑战乐园</h1>
        <p className="mt-1 text-xs text-white/85">完成挑战，收集勋章和宝箱</p>

        {/* 寻宝挑战 banner */}
        <div className="relative mt-4 overflow-hidden rounded-3xl bg-gradient-to-br from-warn to-pink p-4 text-foreground shadow-soft">
          <div className="flex items-center gap-3">
            <div className="text-4xl">🗝️</div>
            <div className="flex-1">
              <p className="text-sm font-extrabold text-foreground">寻宝挑战</p>
              <p className="mt-0.5 text-[11px] text-foreground/80">收集 3 把法治钥匙，开启终点宝箱</p>
            </div>
            <span className="rounded-full bg-white px-2.5 py-1 text-xs font-bold text-brand">2/3</span>
          </div>
          <div className="mt-3 flex items-end justify-between">
            <div className="flex -space-x-2">
              <img src={blueIp} alt="" width={1024} height={1024} className="size-16 object-contain drop-shadow" />
              <img src={pinkIp} alt="" width={1024} height={1024} className="size-16 object-contain drop-shadow" />
            </div>
            <span className="rounded-full bg-white/90 px-3 py-1.5 text-xs font-bold text-brand">即将上线</span>
          </div>
        </div>
      </header>

      {/* 挑战类型 */}
      <section className="px-4 -mt-4">
        <div className="grid grid-cols-2 gap-3">
          {CHALLENGES.map((c) => (
            <div
              key={c.id}
              className={`relative rounded-2xl border border-brand-soft bg-card p-4 shadow-card ${c.soon ? "opacity-80" : ""}`}
            >
              <div className="text-3xl">{c.emoji}</div>
              <p className="mt-2 text-sm font-bold text-foreground">{c.title}</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">{c.desc}</p>
              <div className="mt-2 flex items-center justify-between">
                <span className="rounded-full bg-gold-soft px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                  奖励 {c.reward}
                </span>
                {c.soon ? (
                  <Lock className="size-3.5 text-muted-foreground" />
                ) : (
                  <Sparkles className="size-3.5 text-brand" />
                )}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 每日一题 */}
      <section className="mt-6 px-4">
        <h2 className="mb-3 flex items-center gap-1.5 text-base font-bold text-foreground">
          <Trophy className="size-4 text-gold" /> 每日一题
        </h2>
        <Link
          to="/quiz/$courseId"
          params={{ courseId: "school-safety" }}
          className="block rounded-2xl border-2 border-dashed border-brand bg-brand-soft/50 p-4 active:scale-[0.99]"
        >
          <p className="text-xs font-bold text-brand">📅 今日 · 校园安全</p>
          <p className="mt-1 text-sm font-semibold leading-snug text-foreground">
            学校对学生在校期间的人身安全和健康（ ）。
          </p>
          <p className="mt-2 text-[11px] text-muted-foreground">答对获 +50 积分</p>
        </Link>
      </section>

      {/* 课程小测入口 */}
      <section className="mt-6 px-4 pb-4">
        <h2 className="mb-3 text-base font-bold text-foreground">⚡ 限时小测</h2>
        <div className="space-y-2">
          {COURSES.slice(0, 3).map((c) => (
            <Link
              key={c.id}
              to="/quiz/$courseId"
              params={{ courseId: c.id }}
              className="flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card active:scale-[0.99]"
            >
              <div className="flex size-12 items-center justify-center rounded-xl bg-brand-soft text-2xl">{c.emoji}</div>
              <div className="flex-1">
                <p className="text-sm font-semibold text-foreground">{c.title} 小测</p>
                <p className="text-[11px] text-muted-foreground">5 题 · 约 3 分钟</p>
              </div>
              <span className="rounded-full bg-gold-gradient px-3 py-1 text-xs font-bold text-gold-foreground">挑战</span>
            </Link>
          ))}
        </div>
      </section>

      <TabBar />
    </PhoneFrame>
  );
}
