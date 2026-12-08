"""Throwaway: are the multi-hop chains of the plan (section 6) in the output?

Builds a small graph from what P16 would combine:
- selector edges from Phase 1 (LOCATED_IN from `listings.place_id`,
  PART_OF from the places hierarchy, LISTED_BY from the site);
- the LLM edges of the 50-chunk trial (NEAR, LANDMARK_IN, IN_PROJECT,
  PROJECT_IN), with names resolved to places by the Phase 1 aliases;
- SAME_PROPERTY_AS from the resolver's rule (same locality, area and
  monthly price on two sites).
Then it walks the chains and prints every path it finds, with the
evidence quote of each LLM edge.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from chunks import load

from crawler.core.places import location_parts, normalize_alias

# A spike-sized landmark alias list. The real one is the hand-checked
# landmark seed of P16.
LANDMARK_ALIASES = {
    "lau": "LAU",
    "lau byblos": "LAU",
    "lau beirut": "LAU",
    "lebanese american university": "LAU",
    "الجامعه اللبنانيه الامريكيه": "LAU",
}


def main() -> None:
    folder = Path(sys.argv[1])
    docs = {d["id"]: d for d in load(folder, "docs.jsonl")}
    places = {p["id"]: p for p in load(folder, "places.jsonl")}
    alias: dict[str, set[int]] = defaultdict(set)
    for a in load(folder, "aliases.jsonl"):
        alias[a["alias_normalized"]].add(a["place_id"])
    for p in places.values():
        alias[normalize_alias(p["name_en"])].add(p["id"])
        if p["name_ar"]:
            alias[normalize_alias(p["name_ar"])].add(p["id"])
    rows = [json.loads(line) for line in (folder / "extract_results.jsonl").open(encoding="utf-8")]

    def resolve(name: str) -> int | None:
        """Place name as written -> one place id (narrowest part first)."""
        for part in location_parts(name):
            found = alias.get(normalize_alias(part))
            if found and len(found) == 1:
                return next(iter(found))
        return None

    def ancestors(place_id: int | None) -> list[int]:
        chain = []
        while place_id:
            chain.append(place_id)
            place_id = places[place_id]["parent_id"]
        return chain

    def path_names(place_id: int | None) -> str:
        return " -PART_OF-> ".join(places[p]["name_en"] for p in ancestors(place_id)) or "?"

    # Landmark and project nodes: identity = normalized name + locality.
    near: list[dict] = []
    in_project: list[dict] = []
    for r in rows:
        out = r["output"]
        if not out:
            continue
        ents = {e["id"]: e for e in out["entities"]}
        listing_place = docs[r["doc_id"]]["place_id"]
        located = {}
        for edge in out["edges"]:
            if edge["type"] in ("LANDMARK_IN", "PROJECT_IN") and edge["source"] in ents:
                target = ents.get(edge["target"])
                if target and target["type"] == "Place":
                    located[edge["source"]] = (resolve(target["name"]), edge["evidence"])
        for edge in out["edges"]:
            target = ents.get(edge["target"])
            if edge["source"] != "listing" or not target:
                continue
            if edge["type"] == "NEAR" and target["type"] == "Landmark":
                canonical = LANDMARK_ALIASES.get(normalize_alias(target["name"]), target["name"])
                place, _ = located.get(edge["target"], (None, None))
                near.append(
                    {
                        "doc": r["doc_id"],
                        "landmark": canonical,
                        "as_written": target["name"],
                        "distance": edge.get("distance"),
                        "evidence": edge["evidence"],
                        "landmark_place": place,
                        "landmark_place_source": "LANDMARK_IN" if place else "none",
                        "listing_place": listing_place,
                    }
                )
            if edge["type"] == "IN_PROJECT" and target["type"] == "Project":
                place, _ = located.get(edge["target"], (None, None))
                in_project.append(
                    {
                        "doc": r["doc_id"],
                        "project": target["name"],
                        "evidence": edge["evidence"],
                        "project_place": place,
                    }
                )

    report: dict = {}

    # Chain 1: Listing -NEAR-> LAU -LANDMARK_IN-> place -PART_OF-> Jbeil
    # (district); price <= 600; -LISTED_BY-> agency.
    jbeil = [p for p in places.values() if p["name_en"] == "Jbeil" and p["level"] == "district"]
    jbeil_id = jbeil[0]["id"]
    chain1, lau_all = [], []
    for n in near:
        if n["landmark"] != "LAU":
            continue
        lau_all.append(n)
        if jbeil_id in ancestors(n["landmark_place"]):
            d = docs[n["doc"]]
            row = {
                "listing": f"{d['site']} {d['ref']} (doc {d['id']})",
                "price_monthly": d["price_monthly"],
                "path": f"listing -NEAR({n['distance']})-> LAU -LANDMARK_IN-> "
                + path_names(n["landmark_place"]),
                "agency": d["site"],
                "evidence": n["evidence"],
                "answers_question": (d["price_monthly"] or 1e9) <= 600,
            }
            chain1.append(row)
    report["chain1_lau_byblos"] = chain1
    report["lau_near_edges"] = [
        {
            "doc": n["doc"],
            "as_written": n["as_written"],
            "landmark_place": path_names(n["landmark_place"]),
            "listing_place": path_names(n["listing_place"]),
            "same_as_listing_place": n["landmark_place"] == n["listing_place"],
        }
        for n in lau_all
    ]

    # Chain 2: Listing -SAME_PROPERTY_AS-> Listing (rule), both -LOCATED_IN->
    # Badaro -PART_OF-> Beirut; plus what the LLM said about each.
    chain2 = []
    by_key = defaultdict(list)
    for d in docs.values():
        if d["place_id"] and d["area_m2"] and d["price_monthly"] and d["lang"] == "en":
            by_key[(d["place_id"], d["area_m2"], d["price_monthly"])].append(d)
    for (place_id, area, price), group in by_key.items():
        sites = {d["site"] for d in group}
        if len(sites) > 1 and places[place_id]["name_en"] == "Badaro":
            llm = {
                r["doc_id"]: [
                    e["name"]
                    for e in (r["output"] or {}).get("entities", [])
                    if e["type"] == "Place"
                ]
                for r in rows
                if r["doc_id"] in {d["id"] for d in group}
            }
            chain2.append(
                {
                    "listings": [f"{d['site']} {d['ref']} (doc {d['id']})" for d in group],
                    "rule": f"same locality, {area} m2, ${price}/month",
                    "path": "listing -SAME_PROPERTY_AS-> listing, both -LOCATED_IN-> "
                    + path_names(place_id),
                    "llm_places": llm,
                }
            )
    report["chain2_badaro_pair"] = chain2

    # Chain 3: Listing -IN_PROJECT-> DIYA -PROJECT_IN-> place -PART_OF->
    # district <-PART_OF- localities <-LOCATED_IN- listings.
    chain3 = []
    for p in in_project:
        if "diya" not in p["project"].lower():
            continue
        district = None
        for a in ancestors(p["project_place"]):
            if places[a]["level"] == "district":
                district = a
        others = [
            d
            for d in docs.values()
            if d["id"] != p["doc"] and district in ancestors(d["place_id"]) and d["lang"] == "en"
        ]
        chain3.append(
            {
                "path": f"listing {p['doc']} -IN_PROJECT-> {p['project']} -PROJECT_IN-> "
                + path_names(p["project_place"]),
                "evidence": p["evidence"],
                "other_listings_in_district": len(others),
                "by_site": {
                    s: sum(1 for d in others if d["site"] == s)
                    for s in ("isold", "confidence", "pbm")
                },
            }
        )
    report["chain3_diya"] = chain3
    report["projects_found"] = [
        {"doc": p["doc"], "project": p["project"], "place": path_names(p["project_place"])}
        for p in in_project
    ]
    report["landmarks_found"] = sorted({n["landmark"] for n in near})
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
