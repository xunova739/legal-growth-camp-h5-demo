import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { AGE_GROUPS } from "@/lib/mock-data";
import { defaultProfile, getProfile, clearProfile } from "@/lib/storage";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import bannerCoast from "@/assets/scenes/banner-coast.jpg";
import { Settings, Calendar, ChevronRight, BookOpen, Headphones, NotebookPen } from "lucide-react";
import { useEffect, useState } from "react";

export const Route = createFileRoute("/profile")({
  component: ProfilePage,
});

function ProfilePage() {
  const [p, setP] = useState(defaultProfile());
  const navigate = useNavigate();
  useEffect(() => {
    const x = getProfile();
    if (x) setP(x);
  }, []);

  const ageLabel = AGE_GROUPS.find((g) => g.id === p.age)?.title ?? "小学生";

  return (
    <PhoneFrame>
      {/* 顶部 hero */}
      <header className="relative overflow-hidden bg-brand-gradient pb-6 text-brand-foreground">
        <img src={bannerCoast} alt="" width={1536} height={640} className="absolute inset-0 h-full w-full object-cover opacity-40" />
        <div className="relative px-4 pt-4">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="flex size-14 items-center justify-center rounded-full bg-white text-2xl">👦</div>
              <div>
                <p className="text-base font-bold">{p.nickname}</p>
                <span className="mt-0.5 inline-block rounded-full bg-gold-gradient px-2 py-0.5 text-[10px] font-bold text-gold-foreground">⭐ Lv.{p.level}</span>
              </div>
            </div>
            <button className="flex items-center gap-1 rounded-full bg-white/20 px-3 py-1.5 text-xs">
              <Settings className="size-3.5" /> 设置
            </button>
          </div>

          <div className="mt-4 flex items-end justify-between">
            <div>
              <div className="inline-flex items-center gap-1 rounded-full bg-white/20 px-3 py-1 text-xs">
                <Calendar className="size-3.5" /> 签到已完成
              </div>
              <h2 className="mt-3 text-lg font-extrabold">🌟 我的法治成长 🌟</h2>
              <p className="mt-1 text-[11px] text-white/85">记录成长，见证每一次进步</p>
            </div>
            <div className="flex items-end -space-x-2">
              <img src={blueIp} alt="" width={1024} height={1024} className="size-20 object-contain drop-shadow" />
              <img src={pinkIp} alt="" width={1024} height={1024} className="size-20 object-contain drop-shadow" />
            </div>
          </div>

          <div className="mt-3 grid grid-cols-4 gap-2 rounded-2xl bg-white/95 p-3 text-foreground">
            <Stat label="身份" value={ageLabel} />
            <Stat label="连续学习" value={`${p.streak}天`} />
            <Stat label="总积分" value={`${p.points}`} />
            <Stat label="累计完成" value={`${p.studied}课`} />
          </div>
        </div>
      </header>

      {/* 入口区 */}
      <section className="grid grid-cols-4 gap-3 px-4 pt-5">
        {[
          { emoji: "📜", label: "我的证书" },
          { emoji: "🛡️", label: "我的徽章" },
          { emoji: "📁", label: "收藏课程" },
          { emoji: "🕒", label: "学习记录" },
        ].map((q) => (
          <button key={q.label} className="flex flex-col items-center gap-2">
            <div className="flex size-14 items-center justify-center rounded-2xl bg-brand-soft text-2xl shadow-card">{q.emoji}</div>
            <span className="text-[11px] font-medium text-foreground">{q.label}</span>
          </button>
        ))}
      </section>

      {/* 我的数据 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">📊 我的数据</h2>
        <div className="grid grid-cols-4 gap-2 rounded-2xl bg-card p-3 shadow-card">
          <DataStat icon="📅" label="学习天数" value={`${p.streak}`} unit="天" sub="连续学习" />
          <DataStat icon="📘" label="已学课程" value={`${p.studied}`} unit="课" sub="累计" />
          <DataStat icon="🎯" label="完成挑战" value="3" unit="次" sub="累计" />
          <DataStat icon="✅" label="正确率" value="86%" sub="平均正确率" />
        </div>
      </section>

      {/* 更多服务 */}
      <section className="px-4 pt-5">
        <h2 className="mb-2 text-sm font-bold text-foreground">💙 更多服务</h2>
        <div className="space-y-2">
          <ServiceItem icon={<NotebookPen className="size-4" />} title="错题本" desc="查看错题与解析" />
          <ServiceItem icon={<BookOpen className="size-4" />} title="成长手册" desc="记录点滴，留下足迹" />
          <ServiceItem icon={<Headphones className="size-4" />} title="帮助与设置" desc="使用帮助与账号设置" />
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

function DataStat({ icon, label, value, unit, sub }: { icon: string; label: string; value: string; unit?: string; sub?: string }) {
  return (
    <div className="text-center">
      <div className="text-base">{icon}</div>
      <p className="text-[10px] text-muted-foreground">{label}</p>
      <p className="text-sm font-extrabold text-brand-deep">
        {value}
        {unit && <span className="ml-0.5 text-[10px] font-normal text-muted-foreground">{unit}</span>}
      </p>
      {sub && <p className="text-[9px] text-muted-foreground">{sub}</p>}
    </div>
  );
}

function ServiceItem({ icon, title, desc }: { icon: React.ReactNode; title: string; desc: string }) {
  return (
    <div className="flex items-center gap-3 rounded-2xl bg-card p-3 shadow-card">
      <div className="flex size-10 items-center justify-center rounded-xl bg-brand-soft text-brand">{icon}</div>
      <div className="flex-1">
        <p className="text-sm font-semibold text-foreground">{title}</p>
        <p className="text-[11px] text-muted-foreground">{desc}</p>
      </div>
      <ChevronRight className="size-4 text-muted-foreground" />
    </div>
  );
}
