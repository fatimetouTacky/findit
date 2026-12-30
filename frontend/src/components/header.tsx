"use client";
import Link from "next/link";
import { useTheme } from "next-themes";
import { useI18n } from "./providers";

export function Header() {
  const { t, locale, setLocale } = useI18n();
  const { resolvedTheme, setTheme } = useTheme();
  return (
    <header className="flex flex-wrap items-center gap-4 border-b p-4">
      <Link href="/" className="me-auto font-bold">FindIt</Link>
      <Link href="/posts">{t("search")}</Link>
      <Link href="/account">{t("account")}</Link>
      <button onClick={() => setLocale(locale === "fr" ? "ar" : "fr")}>{locale === "fr" ? "العربية" : "Français"}</button>
      <button aria-label="Theme" onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}>◐</button>
    </header>
  );
}
