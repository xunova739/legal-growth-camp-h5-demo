import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import {
  getChallenges,
  getQuestionsByCourseId,
  getQuizConfig,
  getCoursesByAge,
} from "@/lib/content-service";
import { getCurrentAgeGroup } from "@/lib/progress-service";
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

        {/* 寻宝挑战二期占位 */}
        <div className="relative mt-4 overflow-hidden rounded-3xl bg-gradient-to-br from-muted to-muted-foreground/20 p-4 text-muted-foreground shadow-soft opacity-75">
          <div className="flex items-center gap-3">
            <div className="text-4xl opacity-50">🗝️</div>
            <div className="flex-1">
              <p className="text-sm font-bold text-muted-foreground">寻宝挑战</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground/70">收集法治钥匙，开启宝箱</p>
            </div>
          </div>
          <div className="mt-3 flex items-end justify-between">
            <div className="flex -space-x-2 opacity-50">
              <img
                src={blueIp}
                alt=""
                width={1024}
                height={1024}
                className="size-16 object-contain"
              />
              <img
                src={pinkIp}
                alt=""
                width={1024}
                height={1024}
                className="size-16 object-contain"
              />
            </div>
            <span className="rounded-full bg-muted-foreground/20 px-3 py-1.5 text-xs font-semibold text-muted-foreground">
              二期敬请期待
            </span>
          </div>
        </div>
      </header>

      {/* 挑战类型 - 答题挑战入口 */}
      <section className="px-4 -mt-4">
        <div className="grid grid-cols-2 gap-3">
          {getChallenges().map((c) => (
            <div
              key={c.id}
              className="relative rounded-2xl border border-brand-soft bg-card p-4 shadow-card"
            >
              <div className="text-3xl">{c.emoji}</div>
              <p className="mt-2 text-sm font-bold text-foreground">{c.title}</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">{c.desc}</p>
              <div className="mt-2 flex items-center justify-between">
                <span className="rounded-full bg-gold-soft px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                  奖励 {c.reward}
                </span>
                <Sparkles className="size-3.5 text-brand" />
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

      {/* 课程小测入口 - 使用实际数据 */}
      <section className="mt-6 px-4 pb-4">
        <h2 className="mb-3 text-base font-bold text-foreground">⚡ 限时小测</h2>
        <div className="space-y-2">
          {getCoursesByAge(getCurrentAgeGroup())
            .filter((c) => c.quizConfig)
            .slice(0, 3)
            .map((c) => {
              const questions = getQuestionsByCourseId(c.id);
              const quizConfig = getQuizConfig(c.id);
              const questionCount = quizConfig?.questionCount ?? questions.length;
              const timeMinutes = quizConfig?.timeLimitMinutes ?? Math.ceil(questionCount * 2);
              return (
                <Link
                  key={c.id}
                  to="/quiz/$courseId/intro"
                  params={{ courseId: c.id }}
                  className="flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card active:scale-[0.99]"
                >
                  <div className="flex size-12 items-center justify-center rounded-xl bg-brand-soft text-2xl">
                    {c.emoji}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-foreground">{c.title} 小测</p>
                    <p className="text-[11px] text-muted-foreground">
                      {questionCount} 题 · 约 {timeMinutes} 分钟
                    </p>
                  </div>
                  <span className="rounded-full bg-gold-gradient px-3 py-1 text-xs font-bold text-gold-foreground">
                    挑战
                  </span>
                </Link>
              );
            })}
        </div>
      </section>

      <TabBar />
    </PhoneFrame>
  );
}
