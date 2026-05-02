import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { COURSES } from "@/lib/mock-data";
import { getProfile, defaultProfile } from "@/lib/storage";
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
  useEffect(() => {
    const x = getProfile();
    if (x) setP(x);
  }, []);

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
              <div className="flex size-11 items-center justify-center rounded-full bg-white/90 text-2xl">👦</div>
              <div>
                <p className="text-sm font-semibold">下午好，{p.nickname}！</p>
                <span className="mt-0.5 inline-flex items-center gap-1 rounded-full bg-gold-gradient px-2 py-0.5 text-[10px] font-bold text-gold-foreground">
                  <Star className="size-3 fill-current" /> Lv.{p.level}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-1.5 rounded-full bg-white/20 px-3 py-1.5 text-xs">
              <Calendar className="size-3.5" />
              已连续签到 <span className="font-bold text-warn-soft">{p.streak}</span> 天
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
              <img src={blueIp} alt="蓝小秦" width={1024} height={1024} className="size-24 object-contain drop-shadow-lg" />
              <img src={pinkIp} alt="粉小漫" width={1024} height={1024} loading="lazy" className="size-24 object-contain drop-shadow-lg" />
            </div>
          </div>
        </div>
      </div>

      {/* 数据条 */}
      <section className="px-4 -mt-4">
        <div className="grid grid-cols-4 gap-2 rounded-2xl bg-card p-3 shadow-card">
          <Stat label="学习天数" value={`${p.streak}`} unit="天" />
          <Stat label="累计积分" value={`${p.points}`} />
          <Stat label="徽章" value={`${p.badges}`} unit="枚" />
          <Stat label="证书" value={`${p.certProgress}/5`} />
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
              <div className={`flex size-14 items-center justify-center rounded-2xl text-2xl shadow-card ${q.color}`}>
                {q.emoji}
              </div>
              <span className="text-xs font-medium text-foreground">{q.label}</span>
            </Link>
          ))}
        </div>
      </section>

      {/* 推荐课程 */}
      <section className="px-4 pt-6">
        <SectionTitle icon={<Sparkles className="size-4" />} title="今日推荐" more="查看全部" />
        <div className="mt-3 space-y-3">
          {COURSES.slice(0, 3).map((c) => (
            <Link
              key={c.id}
              to="/study/$courseId"
              params={{ courseId: c.id }}
              className="flex items-center gap-3 rounded-2xl border border-brand-soft bg-card p-3 shadow-card active:scale-[0.99]"
            >
              <div className={`flex size-14 items-center justify-center rounded-xl text-3xl ${colorBg(c.color)}`}>
                {c.emoji}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-foreground">{c.title}</h3>
                  {c.tag && (
                    <span className="rounded-full bg-pink-soft px-1.5 py-0.5 text-[10px] text-pink-foreground">{c.tag}</span>
                  )}
                </div>
                <p className="mt-0.5 text-xs text-muted-foreground">{c.subtitle}</p>
                <div className="mt-1.5 flex items-center gap-3 text-[11px] text-muted-foreground">
                  <span>📚 {c.lessons} 课</span>
                  <span>⏱ {c.duration}</span>
                  <span className="text-brand">{c.difficulty}</span>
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
        {unit && <span className="ml-0.5 text-[10px] font-normal text-muted-foreground">{unit}</span>}
      </p>
      <p className="mt-0.5 text-[10px] text-muted-foreground">{label}</p>
    </div>
  );
}

function SectionTitle({ icon, title, more }: { icon: React.ReactNode; title: string; more?: string }) {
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
  return {
    blue: "bg-brand-soft",
    pink: "bg-pink-soft",
    gold: "bg-gold-soft",
    green: "bg-success-soft",
  }[c] ?? "bg-brand-soft";
}
