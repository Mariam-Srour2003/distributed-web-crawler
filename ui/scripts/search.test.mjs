// The pure parts of the Search page and the listing page (P19 step 3).
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  activeFilters,
  agreedFacts,
  askAddress,
  change,
  documentsSort,
  filtersOffered,
  foundBy,
  graphFacts,
  pageCount,
  plainChanges,
  priceShown,
  readCriteria,
  readView,
  ruleReason,
  seenAndChanged,
  sortsOffered,
  toAddress,
  toLoosen,
  typeGroup,
  withoutFilter,
  withoutFilters,
} from "../src/views/searchParts.ts";

const from = (query) => {
  const params = new URLSearchParams(query);
  return readCriteria((name) => params.get(name));
};

test("address: a search is read back from its address, and written as short as it can be", () => {
  const criteria = from("q=sea%20view&site=pbm&place=12&type=apartment&min=500&max=1500&beds=2&page=3");
  assert.deepEqual(criteria, {
    q: "sea view",
    mode: "words",
    sort: "relevance",
    site: "pbm",
    place: "12",
    type: "apartment",
    minPrice: "500",
    maxPrice: "1500",
    bedrooms: "2",
    page: 3,
  });
  assert.deepEqual(toAddress(criteria), {
    q: "sea view",
    site: "pbm",
    place: "12",
    type: "apartment",
    min: "500",
    max: "1500",
    beds: "2",
    page: "3",
  });
  // The defaults are left out: no words means newest first, page 1, words.
  assert.deepEqual(toAddress(from("")), {});
  assert.deepEqual(toAddress(from("sort=price_asc&mode=meaning")), { mode: "meaning", sort: "price_asc" });
});

test("address: anything malformed is left out", () => {
  const criteria = from("place=abc&min=-5&beds=2.5&page=0&sort=cheapest&mode=other");
  assert.equal(criteria.place, "");
  assert.equal(criteria.minPrice, "");
  assert.equal(criteria.bedrooms, "");
  assert.equal(criteria.page, 1);
  assert.equal(criteria.sort, "newest");
  assert.equal(criteria.mode, "words");
});

test("change: a new filter or new words start again at page 1, a page change does not", () => {
  const criteria = from("q=office&type=office&page=4");
  assert.equal(change(criteria, { site: "pbm" }).page, 1);
  assert.equal(change(criteria, { page: 5 }).page, 5);
  // Clearing the words goes back to the order of the listings.
  assert.equal(change(criteria, { q: "" }).sort, "newest");
  assert.equal(change(from("sort=price_desc"), { q: "villa" }).sort, "relevance");
});

test("sorting and filters: only what the endpoint behind each mode can do", () => {
  assert.deepEqual(sortsOffered(from("")), ["newest", "price_asc", "price_desc"]);
  assert.deepEqual(sortsOffered(from("q=villa")), ["relevance"]);
  assert.deepEqual(filtersOffered(from("q=villa&mode=meaning")), ["site"]);
  assert.equal(filtersOffered(from("q=villa")).length, 6);
  // Meaning without words is a plain listing: every filter applies.
  assert.equal(filtersOffered(from("mode=meaning")).length, 6);
  assert.equal(documentsSort(from("sort=price_asc")), "price_asc");
  assert.equal(documentsSort(from("q=x")), "newest");
});

test("chips: each active filter is one chip, removable alone or all at once", () => {
  const criteria = from("q=sea&site=pbm&type=villa&beds=3&page=2");
  assert.deepEqual(activeFilters(criteria), [
    { key: "site", value: "pbm" },
    { key: "type", value: "villa" },
    { key: "bedrooms", value: "3" },
  ]);
  const without = withoutFilter(criteria, "type");
  assert.equal(without.type, "");
  assert.equal(without.site, "pbm");
  assert.equal(without.page, 1);
  const none = withoutFilters(criteria);
  assert.deepEqual(activeFilters(none), []);
  assert.equal(none.q, "sea");
});

test("empty result: the narrowest filter is offered first, then meaning, then the question", () => {
  assert.deepEqual(toLoosen(from("q=loft&site=pbm&place=4&beds=5&max=300")), [
    "bedrooms",
    "maxPrice",
    "place",
    "site",
    "mode",
  ]);
  assert.deepEqual(toLoosen(from("q=loft&mode=meaning")), []);
  assert.equal(askAddress(from("q=sea%20view%20%26%20parking")), "/ask?q=sea%20view%20%26%20parking");
  assert.equal(askAddress(from("")), "/ask");
});

test("price: as the site gives it, with the monthly figure only when it was computed", () => {
  const yearly = { price_amount: 42000, price_currency: "USD", price_period: "year", price_period_source: "stated:text", price_monthly: 3500 };
  assert.deepEqual(priceShown(yearly), { amount: 42000, currency: "USD", period: "year", periodInferred: false, monthlyComputed: 3500 });
  const monthly = { ...yearly, price_amount: 900, price_period: "month", price_monthly: 900, price_period_source: "inferred:size" };
  assert.deepEqual(priceShown(monthly), { amount: 900, currency: "USD", period: "month", periodInferred: true, monthlyComputed: null });
  const noPeriod = { ...yearly, price_period: "unknown", price_monthly: null };
  assert.equal(priceShown(noPeriod).period, "");
  assert.equal(priceShown(noPeriod).monthlyComputed, null);
  assert.equal(priceShown({ ...yearly, price_amount: null }), null);
  assert.equal(pageCount(0, 12), 1);
  assert.equal(pageCount(25, 12), 3);
});

test("type: every type the filter offers has a group, and a colour with it", () => {
  for (const type of ["apartment", "house", "villa", "chalet"]) assert.equal(typeGroup(type), "home");
  for (const type of ["office", "shop", "commercial", "warehouse", "factory"]) assert.equal(typeGroup(type), "work");
  for (const type of ["building", "land"]) assert.equal(typeGroup(type), "whole");
  assert.equal(typeGroup(null), "other");
  assert.equal(typeGroup("boat"), "other");
});

test("hybrid: a hit says whether words, meaning or both found it", () => {
  const side = (position) => ({ position, score: position === null ? null : 0.3 });
  assert.equal(foundBy({ keywords: side(1), vectors: side(4) }), "both");
  assert.equal(foundBy({ keywords: side(null), vectors: side(2) }), "meaning");
  assert.equal(foundBy({ keywords: side(3), vectors: side(null) }), "words");
  assert.equal(readView("table"), "table");
  assert.equal(readView("anything"), "cards");
  assert.equal(readView(null), "cards");
});

test("graph box: a listing's landmarks, project, amenities and twin, each with its words", () => {
  const nodes = [
    { id: 10, type: "Listing", key: "2193", name: "Apartment in Zouk Mosbeh", name_ar: null },
    { id: 355, type: "Landmark", key: "ndu", name: "Notre Dame University - Louaize (NDU)", name_ar: "جامعة سيدة اللويزة" },
    { id: 7, type: "Site", key: "pbm", name: "PBM", name_ar: null },
    { id: 900, type: "Amenity", key: "parking", name: "parking", name_ar: null },
    { id: 11, type: "Listing", key: "4714", name: "Same flat elsewhere", name_ar: null },
  ];
  const edge = (id, type, target, extra = {}) => ({
    id,
    type,
    source: 10,
    target,
    properties: {},
    evidence: [],
    why: "",
    ...extra,
  });
  const edges = [
    edge(1, "NEAR", 355, {
      properties: { distance: "near" },
      evidence: [
        { passage: "schools , NDU UNIVERSITY , supermarkets", url: "u", document_id: 2193 },
        { passage: "schools , NDU UNIVERSITY , supermarkets", url: "u", document_id: 2193 },
      ],
    }),
    edge(2, "LISTED_BY", 7),
    edge(3, "HAS_AMENITY", 900, { evidence: [{ passage: "covered parking", url: "u", document_id: 2193 }] }),
    // A rule edge: no passage, the rule's reason instead.
    { id: 4, type: "SAME_PROPERTY_AS", source: 11, target: 10, properties: {}, evidence: [], why: "same reference, area and price" },
    // The same fact twice is shown once.
    edge(5, "HAS_AMENITY", 900),
  ];
  const facts = graphFacts(10, nodes, edges);
  assert.deepEqual(facts.NEAR, [
    {
      edge: 1,
      node: 355,
      type: "Landmark",
      name: "Notre Dame University - Louaize (NDU)",
      name_ar: "جامعة سيدة اللويزة",
      distance: "near",
      rests: ["schools , NDU UNIVERSITY , supermarkets"],
      document: null,
    },
  ]);
  assert.equal(facts.HAS_AMENITY.length, 1);
  assert.deepEqual(facts.HAS_AMENITY[0].rests, ["covered parking"]);
  assert.deepEqual(facts.IN_PROJECT, []);
  // The twin is reached against the edge's direction, and links to its document.
  assert.equal(facts.SAME_PROPERTY_AS[0].document, 4714);
  assert.deepEqual(facts.SAME_PROPERTY_AS[0].rests, ["same reference, area and price"]);
});

test("versions: the price first, no change that is not one, first seen and last changed", () => {
  const version = {
    version: 2,
    crawl_time: "2026-12-10T08:00:00Z",
    first: false,
    title_changed: false,
    text_changed: true,
    changed_fields: [
      { field: "furnished", before: false, after: true },
      { field: "bedrooms", before: 2, after: 2 },
      { field: "price_amount", before: 900, after: 1250 },
    ],
  };
  assert.deepEqual(
    plainChanges(version).map((item) => item.field),
    ["price_amount", "furnished"],
  );
  const versions = [
    version,
    { ...version, version: 1, crawl_time: "2026-11-02T08:00:00Z", first: true, changed_fields: [] },
    { ...version, version: 3, crawl_time: "2026-12-12T08:00:00Z" },
  ];
  assert.deepEqual(seenAndChanged(versions), { first: "2026-11-02T08:00:00Z", changed: "2026-12-12T08:00:00Z" });
  assert.deepEqual(seenAndChanged([versions[1]]), { first: "2026-11-02T08:00:00Z", changed: null });
  assert.deepEqual(seenAndChanged([]), { first: null, changed: null });
});

test("two listings agree only on the fields both state alike", () => {
  const a = { property_type: "apartment", place: { id: 7 }, area_m2: 250, price_monthly: 1200, bedrooms: 3 };
  const b = { property_type: "apartment", place: { id: 7 }, area_m2: 250, price_monthly: 1200.4, bedrooms: null };
  assert.deepEqual(agreedFacts(a, b), ["type", "place", "area", "price"]);
  assert.deepEqual(agreedFacts(a, { ...b, place: { id: 8 }, area_m2: 240 }), ["type", "price"]);
  assert.deepEqual(agreedFacts({ ...a, property_type: null }, b).includes("type"), false);
});

test("the rule's name is taken out of its reason", () => {
  assert.deepEqual(ruleReason("resolver rule same_property: pbm 1359 and isold 2146: both of type apartment"), {
    rule: "same_property",
    reason: "pbm 1359 and isold 2146: both of type apartment",
  });
  assert.deepEqual(ruleReason("2 minutes away"), { rule: null, reason: "2 minutes away" });
});
