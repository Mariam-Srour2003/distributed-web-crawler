"""Places of Lebanon, and matching a listing's location text to them.

Each site writes areas its own way: "Achrafieh", "Ashrafieh",
"الأشرفية". Governorates and districts are seeded from
`config/places.yaml`. Localities are learned from the sites: when a
listing says "Hadath, Baabda" and "Baabda" is a known district, "Hadath"
becomes a locality of it.

Matching is by exact alias only (decision D-050). It reads nothing but
the stored location text, so it can be run again over every listing when
the table improves, without crawling.
"""

import re
from pathlib import Path

import yaml
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m

_MARKS = re.compile("[ً-ٰٟـ]")  # Arabic diacritics and elongation
_PUNCTUATION = re.compile(r"[^\w\s]", re.UNICODE)
_SPLIT = re.compile(r"\s*[,،>/|]\s*|\s+-\s+")
_ARABIC_FORMS = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
)
IGNORED_PARTS = frozenset({"lebanon", "لبنان", "liban"})


def normalize_alias(text: str) -> str:
    """The form under which two spellings of one name are equal."""
    lowered = _MARKS.sub("", text.lower()).translate(_ARABIC_FORMS)
    lowered = _PUNCTUATION.sub(" ", lowered).replace("_", " ")
    lowered = " ".join(lowered.split())
    # The article: "El Metn", "Al Hadath", and in Arabic attached: "المتن".
    lowered = re.sub(r"^(?:el|al)\s+", "", lowered)
    lowered = re.sub(r"^ال\s*", "", lowered)
    return lowered


def location_parts(text: str) -> list[str]:
    """ "Hadath, Baabda, Lebanon" -> ["Hadath", "Baabda"], narrow place first."""
    parts = [part.strip() for part in _SPLIT.split(text) if part.strip()]
    return [part for part in parts if normalize_alias(part) not in IGNORED_PARTS]


def seed_places(session: Session, path: str | Path) -> int:
    """Insert the places of the seed file. Safe to repeat."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    added = 0
    for governorate in data["governorates"]:
        parent_id = _ensure_place(session, None, "governorate", governorate)
        added += 1
        for district in governorate.get("districts", []):
            _ensure_place(session, parent_id, "district", district)
            added += 1
    for locality in data.get("localities", []):
        _ensure_locality(session, locality)
        added += 1
    return added


def _ensure_locality(session: Session, entry: dict) -> int:
    """A locality of the seed file, joined with what the crawls learned.

    A site may already have taught the same place under one of its
    spellings ("Dbaye"), or two of them under two spellings. They become
    one place: the listings and the spellings of the others move to it.
    """
    district_id = session.scalar(
        select(m.Place.id).where(m.Place.level == "district", m.Place.name_en == entry["district"])
    )
    if district_id is None:
        raise ValueError(f"places file: unknown district {entry['district']!r}")
    spellings = [entry["en"], entry.get("ar"), *entry.get("aliases", [])]
    names = {normalize_alias(spelling) for spelling in spellings if spelling}
    known = list(
        session.scalars(
            select(m.Place)
            .join(m.PlaceAlias, m.PlaceAlias.place_id == m.Place.id)
            .where(
                m.Place.parent_id == district_id,
                m.Place.level == "locality",
                m.PlaceAlias.alias_normalized.in_(names),
            )
            .distinct()
            .order_by(m.Place.id)
        )
    )
    if known:
        place = known[0]
        place.name_en, place.name_ar, place.source = entry["en"], entry.get("ar"), "seed"
    else:
        place = m.Place(
            parent_id=district_id,
            level="locality",
            name_en=entry["en"],
            name_ar=entry.get("ar"),
            source="seed",
        )
        session.add(place)
    session.flush()

    for other in known[1:]:
        for alias in session.scalars(
            select(m.PlaceAlias.alias).where(m.PlaceAlias.place_id == other.id)
        ):
            _add_alias(session, place.id, alias, "seed")
        session.execute(
            update(m.Listing).where(m.Listing.place_id == other.id).values(place_id=place.id)
        )
        session.delete(other)
    for spelling in spellings:
        if spelling:
            _add_alias(session, place.id, spelling, "seed")
    session.flush()
    return place.id


def _ensure_place(session: Session, parent_id: int | None, level: str, entry: dict) -> int:
    place_id = session.scalar(
        select(m.Place.id).where(
            m.Place.level == level,
            m.Place.name_en == entry["en"],
            m.Place.parent_id.is_(None) if parent_id is None else m.Place.parent_id == parent_id,
        )
    )
    if place_id is None:
        place = m.Place(
            parent_id=parent_id, level=level, name_en=entry["en"], name_ar=entry.get("ar")
        )
        session.add(place)
        session.flush()
        place_id = place.id
    for alias in [entry["en"], entry.get("ar"), *entry.get("aliases", [])]:
        if alias:
            _add_alias(session, place_id, alias, "seed")
    return place_id


def _add_alias(session: Session, place_id: int, alias: str, source: str) -> None:
    session.execute(
        insert(m.PlaceAlias)
        .values(
            place_id=place_id,
            alias=alias,
            alias_normalized=normalize_alias(alias),
            source=source,
        )
        .on_conflict_do_nothing(constraint="uq_place_aliases_once")
    )


def _lookup(session: Session, part: str) -> list[m.Place]:
    return list(
        session.scalars(
            select(m.Place)
            .join(m.PlaceAlias, m.PlaceAlias.place_id == m.Place.id)
            .where(m.PlaceAlias.alias_normalized == normalize_alias(part))
            .distinct()
        )
    )


def match_place(
    session: Session, location_text: str | None, *, source: str
) -> tuple[int | None, str | None]:
    """Find the place a location text names. Returns (place id, how it matched).

    The narrowest part that names exactly one place wins. If the first
    part is unknown and a later part names a district or a governorate,
    the first part is learned as a locality of it.
    """
    if not location_text:
        return None, None
    parts = location_parts(location_text)
    if not parts:
        return None, None

    found: list[tuple[int, m.Place]] = []
    for index, part in enumerate(parts):
        matches = _lookup(session, part)
        if len(matches) == 1:
            found.append((index, matches[0]))
        elif len(matches) > 1:
            # A name that exists in two places: decided by a broader part.
            for later in parts[index + 1 :]:
                broader = {place.id for place in _lookup(session, later)}
                narrowed = [place for place in matches if place.parent_id in broader]
                if len(narrowed) == 1:
                    found.append((index, narrowed[0]))
                    break
            else:
                # A place inside a place of the same name: Beirut the
                # district, in Beirut the governorate. The narrower one.
                parents = {place.parent_id for place in matches}
                narrowest = [place for place in matches if place.id not in parents]
                if len(narrowest) == 1:
                    found.append((index, narrowest[0]))
    if not found:
        return None, "unmatched"

    index, place = found[0]
    if index == 0:
        return place.id, "exact_alias"

    # The narrow part is unknown; a broader one is known. Learn the locality.
    if place.level in ("district", "governorate"):
        # Two workers may meet the same new name at the same moment: one
        # at a time per name, and the second finds what the first added.
        name = normalize_alias(parts[0])
        session.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"{place.id}:{name}"))))
        existing = session.scalar(
            select(m.Place.id)
            .join(m.PlaceAlias, m.PlaceAlias.place_id == m.Place.id)
            .where(m.Place.parent_id == place.id, m.PlaceAlias.alias_normalized == name)
            .limit(1)
        )
        if existing is not None:
            return existing, "exact_alias"
        locality = m.Place(
            parent_id=place.id,
            level="locality",
            name_en=parts[0],
            source=source,
        )
        session.add(locality)
        session.flush()
        _add_alias(session, locality.id, parts[0], source)
        return locality.id, "learned_locality"
    return place.id, "broader_alias"
