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
const STORED_LANGUAGE = "language";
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

export type Params = Record<string, string | number>;

function fill(text: string, params?: Params): string {
  if (params === undefined) {
    return text;
  }
  return text.replace(/\{(\w+)\}/g, (whole, name: string) =>
    name in params ? String(params[name]) : whole,
  );
}

interface I18n {
  language: Language;
  setLanguage: (language: Language) => void;
  /** A text of the language files; {name} parts are filled from params. */
  t: (key: MessageKey, params?: Params) => string;
  /**
   * A text for a value that comes from the data ("types" + "apartment").
   * A value the language files do not know is shown as it is.
   */
  label: (group: string, value: string) => string;
  /** Numbers and dates in the form of the chosen language. */
  number: (value: number) => string;
  date: (value: string) => string;
}

const I18nContext = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(() =>
    window.sessionStorage.getItem(STORED_LANGUAGE) === "ar" ? "ar" : "en",
  );
  const setLanguage = useCallback((next: Language) => {
    window.sessionStorage.setItem(STORED_LANGUAGE, next);
    setLanguageState(next);
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = directions[language];
  }, [language]);

  const value = useMemo<I18n>(() => {
    const locale = language === "ar" ? "ar-LB-u-nu-latn" : "en-GB";
    // Numbers are written the same way in both languages: Western digits,
    // a comma between thousands and a dot before decimals. The Arabic
    // locale of Lebanon writes 1650 as "1.650", which reads as 1.65.
    const numbers = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
    const dates = new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" });
    return {
      language,
      setLanguage,
      t: (key, params) => fill(lookup(messages[language], key), params),
      label: (group, value) => {
        const key = `${group}.${value}`;
        const found = lookup(messages[language], key);
        return found === key ? value : found;
      },
      number: (value) => numbers.format(value),
      date: (value) => {
        const parsed = new Date(value);
        return Number.isNaN(parsed.getTime()) ? value : dates.format(parsed);
      },
    };
  }, [language, setLanguage]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const value = useContext(I18nContext);
  if (value === null) {
    throw new Error("useI18n must be used inside I18nProvider");
  }
  return value;
}
