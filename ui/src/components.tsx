import type { ReactNode } from "react";

import type { PlaceRef } from "./api";
import type { Loaded } from "./hooks";
import { useI18n } from "./i18n";

/** What a part of a view shows while its data is not there. */
export function Waiting<T>({ result }: { result: Loaded<T> }) {
  const { t } = useI18n();
  if (result.state === "loading") {
    return <p className="muted">{t("app.loading")}</p>;
  }
  if (result.state === "error") {
    return (
      <p className="notice notice--bad" role="alert">
        {result.status === 0
          ? t("app.unreachable")
          : result.status === 404
            ? t("app.notFound")
            : t("app.failed")}
      </p>
    );
  }
  return null;
}

const ENTITIES: Record<string, string> = { "&lt;": "<", "&gt;": ">", "&amp;": "&" };

function unescape(text: string): string {
  return text.replace(/&(?:lt|gt|amp);/g, (entity) => ENTITIES[entity]);
}

/**
 * A snippet of the search. The API sends escaped text in which only
 * <mark> and </mark> are tags. It is split on those two and rendered as
 * text and <mark> elements: nothing a website wrote is ever used as HTML.
 */
export function Marked({ html }: { html: string }) {
  const parts: ReactNode[] = [];
  html.split("<mark>").forEach((piece, index) => {
    if (index === 0) {
      parts.push(unescape(piece));
      return;
    }
    const [found, ...rest] = piece.split("</mark>");
    parts.push(<mark key={index}>{unescape(found)}</mark>);
    parts.push(unescape(rest.join("")));
  });
  return <>{parts}</>;
}

/**
 * Names of one place and the place around it, in one language. Arabic is
 * used only when every name has it: a place learned from a website often
 * has no Arabic name, and "Hadath, بعبدا" mixes two scripts.
 */
export function namesIn(
  arabic: boolean,
  names: { en: string | null; ar: string | null }[],
): (string | null)[] {
  const present = names.filter((name) => name.en !== null);
  const allArabic = arabic && present.every((name) => name.ar !== null && name.ar !== "");
  return names.map((name) => (allArabic ? name.ar : name.en));
}

/** "Hadath, Baabda" in the language of the UI. */
export function usePlaceName(): (place: PlaceRef | null) => string | null {
  const { language } = useI18n();
  return (place) => {
    if (place === null) {
      return null;
    }
    const aroundEn =
      place.level === "locality" ? place.district : place.level === "district" ? place.governorate : null;
    const aroundAr =
      place.level === "locality"
        ? place.district_ar
        : place.level === "district"
          ? place.governorate_ar
          : null;
    const [own, around] = namesIn(language === "ar", [
      { en: place.name_en, ar: place.name_ar },
      { en: aroundEn, ar: aroundAr },
    ]);
    return around && around !== own ? `${own}, ${around}` : own;
  };
}
