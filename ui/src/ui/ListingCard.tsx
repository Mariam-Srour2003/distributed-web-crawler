/*
 * One listing as a card (Home's latest listings, the Search results,
 * similar listings) and its price as the site gives it. The band and
 * icon say the kind of property: homes, places of work, whole
 * buildings and land, the rest. No photos: none are stored.
 */
import { Link } from "react-router-dom";

import type { PlaceRef, Variant } from "../api";
import { Marked, usePlaceName } from "../components";
import { useI18n } from "../i18n";
import { priceShown, typeGroup } from "../views/searchParts";
import type { FoundBy, PriceIn, TypeGroup } from "../views/searchParts";
import { Icon } from "./icons";
import type { IconName } from "./iconNames";
import { Badge } from "./parts";

export interface CardListing extends PriceIn {
  id: number;
  site: string;
  title: string;
  property_type: string | null;
  bedrooms: number | null;
  area_m2: number | null;
  removed: boolean;
  location_text: string | null;
  place: PlaceRef | null;
}

export const TYPE_ICON: Record<TypeGroup, IconName> = {
  home: "home",
  work: "building",
  whole: "layers",
  other: "spark",
};

/** The price large, its period as the site gives it, and the monthly figure when computed. */
export function Price({ item, large }: { item: PriceIn; large?: boolean }) {
  const { t, number, label } = useI18n();
  const price = priceShown(item);
  if (price === null) {
    return <p className="price price--none">{t("listing.noPrice")}</p>;
  }
  return (
    <div className={large ? "price price--large" : "price"}>
      <p className="price__main">
        <span dir="ltr" className="price__amount">
          {number(price.amount)} {price.currency}
        </span>{" "}
        <span className="price__period">
          {price.period === "" ? t("listing.noPeriod") : label("periods", price.period)}
        </span>
      </p>
      {(price.monthlyComputed !== null || price.periodInferred) && (
        <p className="price__note">
          {price.monthlyComputed !== null && (
            <span>{t("listing.computed", { amount: number(price.monthlyComputed) })}</span>
          )}
          {price.periodInferred && <Badge tone="warm">{t("search.inferred")}</Badge>}
        </p>
      )}
    </div>
  );
}

export function ListingCard({
  item,
  siteName,
  titleHtml,
  snippetHtml,
  excerpt,
  variants,
  found,
}: {
  item: CardListing;
  siteName: string;
  /** The search's title with the found words marked. */
  titleHtml?: string;
  /** The search's snippet with the found words marked. */
  snippetHtml?: string;
  /** Hybrid search: the passage that was closest. */
  excerpt?: string | null;
  variants?: Variant[];
  found?: FoundBy;
}) {
  const { t, number, label } = useI18n();
  const placeName = usePlaceName();
  const place = placeName(item.place) ?? item.location_text;
  const group = typeGroup(item.property_type);
  return (
    <article className={`listing-card listing-card--${group}`}>
      <div className="listing-card__top">
        <span className="listing-card__type">
          <Icon name={TYPE_ICON[group]} />
          {item.property_type ? label("types", item.property_type) : t("listing.noType")}
        </span>
        <Badge tone="blue">{siteName}</Badge>
        {found !== undefined && <Badge tone={found === "both" ? "teal" : "violet"}>{t(`search.found.${found}`)}</Badge>}
        {item.removed && <Badge tone="bad">{t("search.removed")}</Badge>}
      </div>
      <h3 className="listing-card__title" dir="auto">
        <Link to={`/documents/${item.id}`}>{titleHtml ? <Marked html={titleHtml} /> : item.title}</Link>
      </h3>
      <Price item={item} />
      <ul className="listing-card__facts">
        {place && (
          <li dir="auto">
            <Icon name="pin" />
            {place}
          </li>
        )}
        {item.bedrooms !== null && (
          <li>
            <Icon name="bed" />
            {t("search.bedroomsN", { n: number(item.bedrooms) })}
          </li>
        )}
        {item.area_m2 !== null && (
          <li>
            <Icon name="area" />
            {t("search.area", { n: number(item.area_m2) })}
          </li>
        )}
      </ul>
      {snippetHtml && (
        <p className="listing-card__snippet" dir="auto">
          <Marked html={snippetHtml} />
        </p>
      )}
      {!snippetHtml && excerpt && (
        <p className="listing-card__snippet" dir="auto">
          {excerpt}
        </p>
      )}
      <div className="listing-card__bottom">
        <Link className="listing-card__open" to={`/documents/${item.id}`}>
          {t("home.openListing")}
          <Icon name="arrow" />
        </Link>
        {variants !== undefined && variants.length > 0 && (
          <span className="listing-card__variants">
            {t("search.alsoIn")}{" "}
            {variants.map((variant) => (
              <Link key={variant.id} className="inline-link" to={`/documents/${variant.id}`}>
                {label("languages", variant.lang ?? "en")}
              </Link>
            ))}
          </span>
        )}
      </div>
    </article>
  );
}
