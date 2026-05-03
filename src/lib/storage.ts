import type { AgeGroup } from "./content-types";

const KEY = "fzcyy.profile.v1";

export type Profile = {
  nickname: string;
  age: AgeGroup;
  level: number;
  points: number;
  streak: number;
  studied: number;
  badges: number;
  certProgress: number;
};

const DEFAULT: Profile = {
  nickname: "小明同学",
  age: "primary",
  level: 3,
  points: 1280,
  streak: 12,
  studied: 6,
  badges: 6,
  certProgress: 3,
};

export function getProfile(): Profile | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    return { ...DEFAULT, ...JSON.parse(raw) };
  } catch {
    return null;
  }
}

export function saveProfile(p: Partial<Profile>) {
  if (typeof window === "undefined") return;
  const cur = getProfile() ?? DEFAULT;
  localStorage.setItem(KEY, JSON.stringify({ ...cur, ...p }));
}

export function clearProfile() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(KEY);
}

export function defaultProfile() {
  return DEFAULT;
}
