"use client";
import Link from "next/link";
import { useI18n } from "@/components/providers";

export default function Page() {
  const { t } = useI18n();
  return (
    <div className="mt-16 flex flex-wrap justify-center gap-4">
      <Link className="rounded-lg bg-blue-700 px-8 py-4 text-white" href="/found/new">{t("found")}</Link>
      <Link className="rounded-lg border px-8 py-4" href="/lost/new">{t("lost")}</Link>
    </div>
  );
}
