import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import ar from "./locales/ar.json";
import en from "./locales/en.json";

/*
 * Every text the user sees lives in the language files. Components ask
 * for it by key with t("section.name"). English is the reference: its
 * keys define which keys exist, and scripts/check-i18n.mjs fails the
 * build if the Arabic file does not have exactly the same ones.
 */

type Messages = typeof en;
export type Language = "en" | "ar";

type Leaves<T, Prefix extends string = ""> = {
  [K in keyof T & string]: T[K] extends string ? `${Prefix}${K}` : Leaves<T[K], `${Prefix}${K}.`>;
}[keyof T & string];

export type MessageKey = Leaves<Messages>;

const messages: Record<Language, Messages> = { en, ar };
const directions: Record<Language, "ltr" | "rtl"> = { en: "ltr", ar: "rtl" };

function lookup(source: unknown, key: string): string {
  let node = source;
  for (const part of key.split(".")) {
    if (typeof node !== "object" || node === null) {
      return key;
    }
    node = (node as Record<string, unknown>)[part];
  }
  return typeof node === "string" ? node : key;
}

interface I18n {
  language: Language;
  setLanguage: (language: Language) => void;
  t: (key: MessageKey) => string;
}

const I18nContext = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>("en");

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = directions[language];
  }, [language]);

  const t = useCallback((key: MessageKey) => lookup(messages[language], key), [language]);
  const value = useMemo(() => ({ language, setLanguage, t }), [language, t]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const value = useContext(I18nContext);
  if (value === null) {
    throw new Error("useI18n must be used inside I18nProvider");
  }
  return value;
}
