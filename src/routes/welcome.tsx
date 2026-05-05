import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { getAgeSegments } from "@/lib/content-service";
import type { AgeGroup } from "@/lib/content-types";
import { saveProfile, getProfile } from "@/lib/storage";
import { setCurrentAgeGroup } from "@/lib/progress-service";
import heroCoast from "@/assets/scenes/hero-coast.jpg";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import { Check, ArrowRight } from "lucide-react";

export const Route = createFileRoute("/welcome")({
  component: WelcomePage,
});

const FUTURE_ADULT_ENTRIES = [{ id: "teacher", label: "老师入口" }] as const;

function WelcomePage() {
  const navigate = useNavigate();
  const existing = typeof window !== "undefined" ? getProfile() : null;
  const [nickname, setNickname] = useState(existing?.nickname ?? "");
  const [age, setAge] = useState<AgeGroup>(existing?.age ?? "primary");

  const submit = () => {
    const finalNickname = nickname.trim() || "小同学";
    saveProfile({ nickname: finalNickname, age });
    setCurrentAgeGroup(age);
    navigate({ to: "/home" });
  };

  return (
    <div className="min-h-screen bg-coast">
      <div className="mx-auto min-h-screen w-full max-w-[480px] bg-background pb-32 shadow-2xl">
        {/* 顶部品牌 - IP 首屏主视觉 */}
        <div className="relative">
          <img
            src={heroCoast}
            alt="法治成长营 海岸场景"
            width={1536}
            height={896}
            className="h-56 w-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-background via-background/20 to-transparent" />
          {/* 蓝小秦和粉小漫作为首屏主视觉 */}
          <div className="absolute bottom-3 left-4 right-4 flex items-end justify-between">
            <div>
              <h1 className="text-2xl font-extrabold text-brand-deep drop-shadow-sm">法治成长营</h1>
              <p className="text-xs text-brand-deep/80">和蓝小秦、粉小漫一起，点亮法治知识</p>
            </div>
            <div className="flex items-end -space-x-3">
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
        </div>

        {/* 昵称 */}
        <section className="px-4 pt-5">
          <label className="mb-2 block text-sm font-semibold text-foreground">给自己起个昵称</label>
          <input
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
            placeholder="例如：勇敢的小明"
            maxLength={12}
            className="h-12 w-full rounded-2xl border-2 border-brand-soft bg-secondary px-4 text-sm outline-none focus:border-brand"
          />
        </section>

        {/* 年龄选择 */}
        <section className="px-4 pt-6">
          <h2 className="mb-3 text-sm font-semibold text-foreground">选择你的身份</h2>
          <div className="grid grid-cols-2 gap-3">
            {getAgeSegments().map((g) => {
              const active = g.id === age;
              return (
                <button
                  key={g.id}
                  onClick={() => setAge(g.id)}
                  className={`relative rounded-2xl border-2 p-4 text-left transition ${
                    active
                      ? "border-success bg-success-soft shadow-soft"
                      : "border-brand-soft bg-card hover:border-brand"
                  }`}
                >
                  {active && (
                    <span className="absolute right-2 top-2 flex size-6 items-center justify-center rounded-full bg-success text-success-foreground">
                      <Check className="size-3.5" />
                    </span>
                  )}
                  <div className="text-3xl">{g.emoji}</div>
                  <div className="mt-2 text-sm font-bold text-foreground">{g.title}</div>
                  <div className="mt-0.5 inline-block rounded-full bg-brand-soft px-2 py-0.5 text-[10px] text-brand">
                    {g.tag}
                  </div>
                  <p className="mt-2 text-xs leading-tight text-muted-foreground">{g.desc}</p>
                </button>
              );
            })}
          </div>
          <p className="mt-4 text-center text-xs text-muted-foreground">
            {FUTURE_ADULT_ENTRIES[0].label} · 即将上线
          </p>
        </section>

        {/* CTA */}
        <div className="fixed inset-x-0 bottom-0 z-30">
          <div className="mx-auto w-full max-w-[480px] bg-background/95 px-4 pt-3 pb-[max(1rem,env(safe-area-inset-bottom))] backdrop-blur">
            <button
              onClick={submit}
              className="flex h-14 w-full items-center justify-center gap-2 rounded-full bg-gold-gradient text-base font-bold text-gold-foreground shadow-soft active:scale-[0.98]"
            >
              确认身份，进入成长营
              <ArrowRight className="size-5" />
            </button>
            <p className="mt-2 text-center text-[11px] text-muted-foreground">
              可在「我的-设置」中重新切换
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
