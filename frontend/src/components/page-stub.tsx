"use client";
import { useI18n } from "./providers";

export function PageStub({ title, owner }: { title: Parameters<ReturnType<typeof useI18n>["t"]>[0]; owner: string }) {
  const { t } = useI18n();
  return (
    <section>
      <h1 className="text-2xl font-bold">{t(title)}</h1>
      <p className="mt-2 opacity-60">{t("todo")} ({owner})</p>
    </section>
  );
}
