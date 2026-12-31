"use client";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ThemeProvider } from "next-themes";
import fr from "@/messages/fr.json";
import ar from "@/messages/ar.json";
import type { Locale } from "@/lib/constants";

type Key = keyof typeof fr;
const I18n = createContext<{ locale: Locale; t: (k: Key) => string; setLocale: (l: Locale) => void } | null>(null);

export function Providers({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>("fr");
  useEffect(() => {
    if (localStorage.getItem("locale") === "ar") setLocale("ar");
  }, []);
  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === "ar" ? "rtl" : "ltr";
  }, [locale]);
  const change = (l: Locale) => { localStorage.setItem("locale", l); setLocale(l); };
  const t = (k: Key) => (locale === "ar" ? ar : fr)[k];
  return (
    <ThemeProvider attribute="class" defaultTheme="system">
      <I18n.Provider value={{ locale, t, setLocale: change }}>{children}</I18n.Provider>
    </ThemeProvider>
  );
}

export function useI18n() {
  const value = useContext(I18n);
  if (!value) throw new Error("Providers missing");
  return value;
}
