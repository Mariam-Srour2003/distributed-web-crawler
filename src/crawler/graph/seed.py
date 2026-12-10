"""The landmark seed (`graph/landmarks.yaml`): loading, matching, resolving.

The seed is the list of landmarks and projects the graph may use. The
`extract` job proposes names; a name becomes a node only if it is an
alias of a seed entry *and* the listing's place lets it be that entry
(`resolve`). This is what keeps "schools", "shops" and "a well-known
centre" out of the graph (P12 spike, section 3).

Nothing here calls a model or the database.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from crawler.core.places import normalize_alias
from crawler.graph import ontology

KINDS = frozenset(
    {
        "university",
        "hospital",
        "mall",
        "school",
        "hotel",
        "embassy",
        "museum",
        "square",
        "souk",
        "sight",
        "park",
        "transport",
        "office",
        "project",
    }
)
_ARABIC_FORMS = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
)
# "الأميركية" and "الأمريكية" are one word written two ways.
_ARABIC_SPELLINGS = (("الاميركيه", "الامريكيه"),)


class SeedError(ValueError):
    """The seed file is not usable; the message says which entry and why."""


@dataclass(frozen=True)
class SeedEntry:
    key: str
    kind: str
    en: str
    ar: str
    aliases: tuple[str, ...]
    # ("Blat", "Jbeil") for a locality, ("Koura",) for a district.
    place: tuple[str, ...]
    only_in: tuple[str, ...] = ()
    note: str = ""
    fixed: str = ""

    @property
    def node_type(self) -> str:
        return ontology.PROJECT if self.kind == "project" else ontology.LANDMARK

    @property
    def names(self) -> tuple[str, ...]:
        """Every spelling: the two names, then the aliases, without repeats."""
        seen: dict[str, str] = {}
        for name in (self.en, self.ar, *self.aliases):
            if name and normalize_alias(name) not in seen:
                seen[normalize_alias(name)] = name
        return tuple(seen.values())


def load(path: str | Path) -> list[SeedEntry]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    entries: list[SeedEntry] = []
    keys: set[str] = set()
    for raw in data.get("landmarks", []):
        key = raw.get("key")
        for name in ("key", "kind", "en", "ar", "place"):
            if not raw.get(name):
                raise SeedError(f"seed entry {key!r}: '{name}' is missing")
        if raw["kind"] not in KINDS:
            raise SeedError(f"seed entry {key!r}: unknown kind {raw['kind']!r}")
        if key in keys:
            raise SeedError(f"seed entry {key!r} appears twice")
        keys.add(key)
        place = tuple(part.strip() for part in str(raw["place"]).split(","))
        if not 1 <= len(place) <= 2:
            raise SeedError(f"seed entry {key!r}: place must be 'Locality, District' or 'District'")
        entries.append(
            SeedEntry(
                key=key,
                kind=raw["kind"],
                en=raw["en"],
                ar=raw["ar"],
                aliases=tuple(raw.get("aliases") or ()),
                place=place,
                only_in=tuple(raw.get("only_in") or ()),
                note=raw.get("note", ""),
                fixed=raw.get("fixed", ""),
            )
        )
    return entries


# --- Finding mentions in text -----------------------------------------------------


def fold(text: str) -> str:
    """Lower case without accents and Arabic letter variants, the same length."""
    out = []
    for char in text:
        base = unicodedata.normalize("NFKD", char)[0]
        out.append(base if len(base) == 1 else char)
    return "".join(out).lower().translate(_ARABIC_FORMS)


def _pattern(alias: str) -> re.Pattern[str]:
    """The whole alias, words apart by anything that is not a letter or digit."""
    words = [re.escape(word) for word in re.findall(r"\w+", fold(alias))]
    body = r"[\W_]+".join(words)
    for spellings in _ARABIC_SPELLINGS:
        either = "(?:" + "|".join(spellings) + ")"
        body = re.sub("|".join(spellings), either, body)
    return re.compile(rf"(?<!\w){body}(?!\w)")


def _bare(name: str) -> str:
    return name.removeprefix("the ")


def _is_acronym(alias: str) -> bool:
    return alias.isascii() and alias.isupper() and len(alias) <= 5


@dataclass(frozen=True)
class Mention:
    entry: SeedEntry
    alias: str
    start: int
    end: int


@dataclass
class Matcher:
    """Finds the seed's names in a text, the longest name first."""

    entries: list[SeedEntry]
    _patterns: list[tuple[re.Pattern[str], str, SeedEntry]] = field(default_factory=list)

    def __post_init__(self) -> None:
        for entry in self.entries:
            for name in entry.names:
                self._patterns.append((_pattern(name), name, entry))
        self._patterns.sort(key=lambda item: -len(item[1]))

    def mentions(self, text: str) -> list[Mention]:
        """Every place where a seed name stands in the text.

        One stretch of text gives one mention per entry that owns the
        name ("LAU" gives both campuses; `resolve` chooses). A short
        name inside a longer one that matched ("AUB" in "AUB Medical
        Center") is not counted.
        """
        folded = fold(text)
        found: list[Mention] = []
        taken: list[tuple[int, int, str]] = []
        for pattern, alias, entry in self._patterns:
            for match in pattern.finditer(folded):
                start, end = match.span()
                if _is_acronym(alias) and text[start:end] != alias:
                    continue  # an acronym is matched as written: "ACS", not "acs"
                inside_longer = any(
                    s <= start and end <= e and (s, e) != (start, end) for s, e, _ in taken
                )
                if inside_longer or (start, end, entry.key) in taken:
                    continue
                taken.append((start, end, entry.key))
                found.append(Mention(entry, alias, start, end))
        return sorted(found, key=lambda mention: (mention.start, mention.entry.key))

    def by_name(self, name: str) -> list[SeedEntry]:
        """The entries one of whose names is exactly this name.

        A leading "the" does not count: the seed has "the airport", and
        the model gives "airport". The evidence must still say the
        seed's own name, which `validate` checks.
        """
        wanted = _bare(normalize_alias(name))
        return [
            entry
            for entry in self.entries
            if any(_bare(normalize_alias(alias)) == wanted for alias in entry.names)
        ]


# --- Which entry a mention means ----------------------------------------------------


def admits(entry: SeedEntry, place_chain: list[str]) -> bool:
    """Whether a listing in `place_chain` may mention this entry.

    `place_chain` is the listing's place and the places above it,
    narrowest first: ["Blat", "Jbeil", "Mount Lebanon"]. An entry with
    `only_in` is admitted only if one of those names is in the chain.
    """
    if not entry.only_in:
        return True
    chain = {normalize_alias(name) for name in place_chain}
    return any(normalize_alias(name) in chain for name in entry.only_in)


def resolve(candidates: list[SeedEntry], place_chain: list[str]) -> tuple[SeedEntry | None, str]:
    """Choose among the entries that share a name. Returns (entry, reason).

    1. Entries whose `only_in` does not admit the listing's place are out.
    2. One left: it is the entry.
    3. Several left: the one that stands in the listing's own locality,
       if exactly one does; otherwise the name is ambiguous here.

    Before all that: a name that is the listing's own locality is the
    place, not a landmark near it ("is_the_place").
    """
    candidates = list({entry.key: entry for entry in candidates}.values())
    if not candidates:
        return None, "not_in_seed"
    locality = normalize_alias(place_chain[0]) if place_chain else ""
    # PBM names neighbourhoods after their landmark ("Beirut, Hotel Dieu",
    # "Lycee"): there the name is the listing's place, not something near it.
    if locality and all(
        locality in {normalize_alias(name) for name in entry.names} for entry in candidates
    ):
        return None, "is_the_place"
    admitted = [entry for entry in candidates if admits(entry, place_chain)]
    if not admitted:
        return None, "wrong_place"
    if len(admitted) == 1:
        return admitted[0], "seed"
    local = [entry for entry in admitted if normalize_alias(entry.place[0]) == locality]
    if len(local) == 1:
        return local[0], "seed, by locality"
    return None, "ambiguous"
