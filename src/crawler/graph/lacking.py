"""The names the seed lacks: the second check file (P16, entry #79).

The model may only end a `NEAR` or `IN_PROJECT` edge at a landmark or a
project of the seed (`graph/landmarks.yaml`). A name it gives that the
seed does not know is refused and stored (`landmark_not_in_seed`,
`project_not_in_seed`). This module lists those names, ranked by the
number of listings that gave them, for Mariam to mark. Nothing from the
list enters the seed before she marks it.

**What is left out, and the rule.** A name is left out when nothing is
left of it after taking away

1. every place the graph knows (a locality, a district, a governorate,
   by any of its spellings), and
2. the general words of `GENERAL` below (highway, road, restaurants,
   schools, amenities, the, all, ...).

So "Hamra", "the highway", "Jbeil main road" and "Beirut's top
restaurants" are left out: a plain place is already in the graph as a
place (`LOCATED_IN`), and a general word names no one thing that an
edge could end at. "Beirut port" stays (the word "port" is left), and
so does "Armenia street". The names left out are listed at the end of
the file with their counts, so the rule can be checked.

A third group is left out with no judgement either: a name the seed
already knows, under the other type. The model called "Aqua Marina" a
landmark; the seed has it as a project, so the edge was refused for its
type, not because the seed lacks the name. These are listed apart with
the entry of the seed they name.

The general words were written in two steps, both before any name was
marked: a first list on the partial run, and a second one on
2026-12-09 after the full run, when the list still held phrases such as
"prime location", "everything" and "students" (`_GENERAL_AFTER_RUN`).

Names are grouped by their normalized form (case, marks, the article);
an English and an Arabic name of one thing are two rows.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import text

from crawler.core.db import session_scope
from crawler.core.places import normalize_alias
from crawler.graph import build, ontology, seed
from crawler.graph import names as graph_names

REASONS = ("landmark_not_in_seed", "project_not_in_seed")
BLANK = "Check: [ ] add to the seed   [ ] leave out   Note:"
LINE = re.compile(r"^Check: \[([ x])\] add to the seed   \[([ x])\] leave out   Note:.*$")
EXAMPLES = 3

_GENERAL = """
a an the and or of in on at to from with by for its it is s all any every most many other
main major top best prime key essential important various several nearby near close
vibrant famous popular well known sought after
highway highways autostrad autostrade autoroute road roads street streets avenue boulevard
roundabout intersection bridge exit entrance side
area areas district districts neighborhood neighborhoods neighbourhood neighbourhoods region
city town village center centre centers centres central downtown heart souk souks
amenities amenity services service facilities facility needs necessities
restaurants restaurant cafes cafe cafés café pubs bars nightlife lifestyle shops shop stores
store shopping supermarket supermarkets malls mall markets market bakeries pharmacies
pharmacy banks bank schools school universities university colleges college hospitals
hospital clinics churches church mosques mosque gyms gym parks park
beach beaches sea seaside coast mountain mountains
transportation transport public business commercial residential offices office
building buildings complex project compound tower gated
الاوتوستراد اوتوستراد الطريق طريق السريع الرئيسي الرئيسيه العام الشارع شارع
خدمات الخدمات مطاعم المطاعم مدارس المدارس جامعات الجامعات مستشفيات المستشفيات
محلات المحلات اسواق الاسواق السوق سوق البحر الشاطئ منطقه المنطقه وسط المدينه مدينه
جميع كل من في على و قرب قريب
"""

# Added once, on 2026-12-09, after the full run and before any mark.
_GENERAL_AFTER_RUN = """
location locations strategic everything students student hotels hotel daily everyday
attractions attraction calm quiet new brand luxurious luxury high end modern beautiful
landmark landmarks apartment ceiling lobby courtyards parking lot lots spot spots big
pool pools swimming level playgrounds nature green surroundings surrounding hub hubs local
embassies government industrial businesses zone activities establishments foot traffic
access way dead year old 1 workplaces workshops suburb vital reputable renowned retail
utilities touristic shore sandy front life night lounges officers municipality
necessities one a1 residence residences towers padel courts coastal ski slopes slope
مرافق المرافق متاجر المتاجر مكاتب مقاهي بنوك عيادات جامعه طرق رييسيه الرييسيه السريعه
الساحلي ساحلي الاساسيه اهم مراكز التجاريه تجاريه انشطه الانشطه مكان الاقامه واماكن السهر
شاطي منحدرات التزلج ووسايل النقل كورنيش البحري الكبري السوبر ماركت المحيطه حيويه اعمال
"""


def _words(text_: str) -> list[str]:
    return graph_names.words_of(text_)


GENERAL = frozenset(
    word for line in (_GENERAL + _GENERAL_AFTER_RUN).split("\n") for word in _words(line)
)


@dataclass
class Lacking:
    """One name the seed lacks, with the listings that gave it."""

    name: str  # as most listings' answers wrote it
    key: str  # normalized
    kinds: Counter = field(default_factory=Counter)  # Landmark / Project, as the model said
    listings: set[int] = field(default_factory=set)
    examples: list[dict[str, Any]] = field(default_factory=list)


def left_over(name: str, names: graph_names.Names) -> tuple[list[str], bool]:
    """(the words that are neither a place nor general, whether a place was named)."""
    words = _words(name)
    covered: set[int] = set()
    for found in names.find(name, frozenset({ontology.PLACE})):
        covered.update(range(found.start, found.end))
    left = [
        word for index, word in enumerate(words) if index not in covered and word not in GENERAL
    ]
    return left, bool(covered)


def in_seed(name: str, matcher: seed.Matcher | None) -> str | None:
    """The key of the seed entry this name is a name of, whatever its type."""
    if matcher is None:
        return None
    found = matcher.by_name(name) or [mention.entry for mention in matcher.mentions(name)]
    return found[0].key if found else None


def why_left_out(
    name: str, names: graph_names.Names, matcher: seed.Matcher | None = None
) -> str | None:
    """ "seed", "place", "general", or None when the name stays in the list."""
    if in_seed(name, matcher):
        return "seed"
    left, place = left_over(name, names)
    if left:
        return None
    return "place" if place else "general"


def marks_of(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    marks: dict[str, str] = {}
    key = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            key = line[4:].strip()
        elif key and LINE.match(line):
            marks[key] = line
    return marks


_REJECTS = """
SELECT r.reason, r.item->>'name', r.item->>'evidence', r.item->>'target_type',
       coalesce(n.merged_into, n.id, -r.document_id) AS listing,
       d.url, d.site_key, concat_ws(', ', p.name_en, pd.name_en)
FROM kg_rejects r
JOIN documents d ON d.id = r.document_id
LEFT JOIN kg_nodes n ON n.type = 'Listing' AND n.key = r.document_id::text
LEFT JOIN listings l ON l.document_id = r.document_id
LEFT JOIN places p ON p.id = l.place_id
LEFT JOIN places pd ON pd.id = p.parent_id
WHERE r.reason = ANY(:reasons) AND coalesce(r.item->>'name', '') <> ''
ORDER BY r.id
"""

HEAD = """# Second check of the seed: names the model gave that the seed lacks

Written by `crawler graph lacking`. The model named these as landmarks
or projects in the listings; the seed (`graph/landmarks.yaml`) does not
know them, so each was refused and no edge was made. They are ranked by
the number of listings that name them. **Nothing from this list enters
the seed before it is marked here.**

For each name put an `x` in one box. **add to the seed**: it is one
real landmark or project, worth an edge; write after "Note:" what it
is and where it stands if the examples do not say. **leave out**: it is
not one thing (a kind of place, a street, a wrong reading).

Left out of the list by a rule, with no judgement: a name of which
nothing is left after taking away every place the graph knows and the
general words (highway, road, restaurants, schools, amenities, ...; the
full list is `GENERAL` in `src/crawler/graph/lacking.py`). Those names
are at the end of this file with their counts.

{names} names from {listings} listings are refused for this reason in all:
{shown} are listed below, {out_place} are plain place names,
{out_general} are general words and {out_seed} are in the seed already
under the other type.

Marks so far: {add} to add, {leave} to leave out, {unmarked} not marked.
Writing this file again keeps the marks and the notes.

"""


def collect(
    session: Any, names: graph_names.Names, matcher: seed.Matcher | None = None
) -> tuple[list[Lacking], dict[str, Lacking]]:
    """(the names that stay, ranked; the names left out by the rule, by key)."""
    grouped: dict[str, Lacking] = {}
    written: dict[str, Counter] = defaultdict(Counter)
    for reason, name, evidence, kind, listing, url, site_key, place in session.execute(
        text(_REJECTS), {"reasons": list(REASONS)}
    ):
        key = normalize_alias(name)
        if not key:
            continue
        entry = grouped.setdefault(key, Lacking(name=name, key=key))
        written[key][name.strip()] += 1
        entry.kinds[kind or ("Project" if reason == REASONS[1] else "Landmark")] += 1
        if listing not in entry.listings and len(entry.examples) < EXAMPLES:
            entry.examples.append(
                {"evidence": evidence or "", "url": url, "site": site_key, "place": place or ""}
            )
        entry.listings.add(listing)
    for key, entry in grouped.items():
        entry.name = written[key].most_common(1)[0][0]
    kept = [entry for entry in grouped.values() if why_left_out(entry.name, names, matcher) is None]
    kept.sort(key=lambda entry: (-len(entry.listings), entry.key))
    out = {key: entry for key, entry in grouped.items() if entry not in kept}
    return kept, out


def write(out: Path) -> dict[str, Any]:
    with session_scope() as session:
        names = graph_names.load(session, frozenset({ontology.PLACE}))
        matcher = seed.Matcher(build.seed_entries(session))
        kept, left_out = collect(session, names, matcher)
        reasons = {key: why_left_out(entry.name, names, matcher) for key, entry in left_out.items()}
        known = {key: in_seed(entry.name, matcher) for key, entry in left_out.items()}
    marks = marks_of(out)
    body: list[str] = []
    add = leave = 0
    for number, entry in enumerate(kept, start=1):
        title = entry.key
        line = marks.get(title, BLANK)
        match = LINE.match(line)
        add += bool(match and match.group(1) == "x" and match.group(2) != "x")
        leave += bool(match and match.group(2) == "x" and match.group(1) != "x")
        kinds = ", ".join(f"{kind} {count}" for kind, count in entry.kinds.most_common())
        body += [
            f"### {title}",
            "",
            f"{number}. **{entry.name}**: {len(entry.listings)} listings. "
            f"The model gave it as: {kinds}.",
            "",
        ]
        for example in entry.examples:
            body.append(
                f"- “{' '.join(example['evidence'].split())}” "
                f"({example['site']}, {example['place'] or 'no place'}) <{example['url']}>"
            )
        body += ["", line, ""]
    tail = ["## Left out by the rule", ""]
    for reason, label in (("place", "Plain place names"), ("general", "General words")):
        rows = sorted(
            (entry for key, entry in left_out.items() if reasons[key] == reason),
            key=lambda entry: (-len(entry.listings), entry.key),
        )
        tail += [
            f"**{label}** ({len(rows)}): "
            + "; ".join(f"{entry.name} ({len(entry.listings)})" for entry in rows),
            "",
        ]
    rows = sorted(
        (entry for key, entry in left_out.items() if reasons[key] == "seed"),
        key=lambda entry: (-len(entry.listings), entry.key),
    )
    tail += [
        f"**Already in the seed under the other type** ({len(rows)}): "
        + "; ".join(
            f"{entry.name} ({len(entry.listings)}, seed entry `{known[entry.key]}`)"
            for entry in rows
        ),
        "",
    ]
    everything = kept + list(left_out.values())
    listings = {listing for entry in everything for listing in entry.listings}
    counts = Counter(reasons.values())
    head = HEAD.format(
        names=len(everything),
        listings=len(listings),
        shown=len(kept),
        out_place=counts["place"],
        out_general=counts["general"],
        out_seed=counts["seed"],
        add=add,
        leave=leave,
        unmarked=len(kept) - add - leave,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(head + "\n".join(body) + "\n" + "\n".join(tail), encoding="utf-8", newline="\n")
    return {
        "file": str(out),
        "names": len(everything),
        "listed": len(kept),
        "left_out_place": counts["place"],
        "left_out_general": counts["general"],
        "left_out_in_seed": counts["seed"],
        "marked_add": add,
        "marked_leave": leave,
    }


# --- The check file of the Arabic place names ------------------------------------------

PLACES_HEAD = """# Check of the Arabic place names

`config/place-names-ar.yaml` gives an Arabic name to {total} localities.
The names were written by hand for this project and are not yet
checked. They are used in two places: as other names of the Place nodes
of the graph, and to find a place that a question names in Arabic
letters (retrieval then also looks for its Latin spellings).

A wrong name here makes a question in Arabic find the wrong place, or
none. **Mark only what is wrong**: write the right Arabic name, or
"remove", in the last column of the row. An empty last column means the
name is right. Rows are ordered by district, then by the number of
listings in the locality, so the names that matter most come first.

Localities with no Arabic name ({missing}) are listed at the end; write
a name next to one to add it.

Writing this file again keeps what the last column holds.

"""

_PLACES = """
SELECT coalesce(d.name_en, ''), p.name_en,
       (SELECT count(*) FROM listings l WHERE l.place_id = p.id)
FROM places p LEFT JOIN places d ON d.id = p.parent_id
WHERE p.level = 'locality'
ORDER BY 1, 3 DESC, 2
"""
_TABLE_HEAD = (
    "| Locality | Arabic name (other spellings) | Listings | Wrong? Write the right name |"
)
_ROW = re.compile(r"^\| (.+?) \| (.*?) \| (\d+) \| ?(.*?) ?\|$")


def place_notes(path: Path) -> dict[tuple[str, str], str]:
    """(district, locality) -> what the last column of its row holds."""
    notes: dict[tuple[str, str], str] = {}
    if not path.exists():
        return notes
    district = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            district = line[3:].strip()
        match = _ROW.match(line)
        if match and match.group(4).strip() and match.group(1) != "Locality":
            notes[(district, match.group(1))] = match.group(4).strip()
    return notes


def write_place_names(out: Path, names_file: str) -> dict[str, Any]:
    from crawler.graph import build

    arabic = build.arabic_place_names(names_file)
    with session_scope() as session:
        rows = [tuple(row) for row in session.execute(text(_PLACES))]
    notes = place_notes(out)
    body: list[str] = []
    missing: list[tuple[str, str, int]] = []
    current = None
    named = 0
    for district, locality, listings in rows:
        given = arabic.get((normalize_alias(district), normalize_alias(locality)))
        if not given:
            missing.append((district, locality, listings))
            continue
        named += 1
        if district != current:
            current = district
            body += [
                "",
                f"## {district}",
                "",
                _TABLE_HEAD,
                "|---|---|---|---|",
            ]
        shown = given[0] + (f" ({'، '.join(given[1:])})" if len(given) > 1 else "")
        note = notes.get((district, locality), "")
        body.append(f"| {locality} | {shown} | {listings} | {note} |")
    body += [
        "",
        "## No Arabic name",
        "",
        _TABLE_HEAD,
        "|---|---|---|---|",
    ]
    for district, locality, listings in sorted(missing, key=lambda row: (-row[2], row[0], row[1])):
        label = f"{locality} ({district})" if district else locality
        note = notes.get(("No Arabic name", label), "")
        body.append(f"| {label} |  | {listings} | {note} |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        PLACES_HEAD.format(total=named, missing=len(missing)) + "\n".join(body) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return {"file": str(out), "named": named, "no_arabic_name": len(missing), "notes": len(notes)}
