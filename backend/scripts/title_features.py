"""Conservative source normalization and explicitly heuristic thematic features."""

import ast
import html
import json
import math
import re
from datetime import date

MISSING = {"", "-", "n/a", "none", "null", "nan", "untitled", "tba", "tbd", "unknown"}
LANGUAGES = dict(
    zip(
        "english hindi gujarati tamil telugu malayalam kannada korean japanese".split(),
        "en hi gu ta te ml kn ko ja".split(),
        strict=True,
    )
)
LANGUAGES.update(
    french="fr",
    spanish="es",
    german="de",
    portuguese="pt",
    chinese="zh",
    russian="ru",
    arabic="ar",
    turkish="tr",
    thai="th",
    bengali="bn",
    punjabi="pa",
    marathi="mr",
    urdu="ur",
    indonesian="id",
    dutch="nl",
    swedish="sv",
    danish="da",
    norwegian="no",
    polish="pl",
    hebrew="he",
    vietnamese="vi",
    filipino="tl",
    cantonese="cn",
)


def clean(value):
    text = " ".join(re.sub(r"<[^>]{1,200}>", " ", html.unescape(str(value or ""))).split())
    return "" if text.casefold() in MISSING else text


def items(value):
    text = clean(value)
    if not text or len(text) > 32000:
        return []
    if text.startswith(("[", "{")):
        try:
            parsed = json.loads(text)
        except ValueError:
            try:
                parsed = ast.literal_eval(text)
            except (SyntaxError, ValueError, RecursionError):
                return []
        if isinstance(parsed, dict):
            parsed = parsed.get("keywords", parsed.get("results", [parsed]))
        if not isinstance(parsed, list):
            return []
    else:
        parsed = re.split(r"[,|;]", text)
    names = [x.get("name") if isinstance(x, dict) else x for x in parsed]
    return list(
        dict.fromkeys(clean(x).casefold() for x in names if isinstance(x, str) and clean(x))
    )


def number(value, low, high, integer=False):
    try:
        n = float(value)
        if math.isfinite(n) and low <= n <= high and (not integer or n.is_integer()):
            return int(n) if integer else n
    except (TypeError, ValueError):
        pass
    return None


def normalize(row, kind, cutoff):
    movie = kind == "movies"
    if str(row.get("adult", "")).strip().lower() not in {"false", "0", "no", "f"}:
        return None, "adult_or_unknown"
    status = clean(row.get("status")).lower()
    allowed = (
        {"released"}
        if movie
        else {"returning series", "ended", "canceled", "cancelled", "released"}
    )
    if status not in allowed:
        return None, "release_status"
    try:
        released = date.fromisoformat(row.get("release_date" if movie else "first_air_date", ""))
        if not date(1870, 1, 1) <= released <= cutoff:
            raise ValueError
    except (ValueError, TypeError):
        return None, "release_date"
    source_id = number(row.get("id"), 1, 2**53 - 1, True)
    title = next(
        (
            clean(row.get(k))
            for k in ("title", "name", "original_title", "original_name")
            if clean(row.get(k))
        ),
        "",
    )
    if not source_id or not any(c.isalnum() for c in title):
        return None, "identity"
    overview = clean(row.get("overview"))
    if (
        len(overview) < 40
        or len(set(overview.casefold().split())) < 6
        or "no overview" in overview.lower()
    ):
        return None, "insufficient_overview"
    lang = clean(row.get("original_language")).lower()
    lang = LANGUAGES.get(lang, lang)
    lang = lang if re.fullmatch("[a-z]{2,3}", lang) else "und"
    raw_runtime = (
        row.get("runtime") if movie else row.get("episode_run_time", row.get("episode_runtime"))
    )
    if not movie and str(raw_runtime).startswith("["):
        try:
            values = json.loads(raw_runtime)
            raw_runtime = next((v for v in values if number(v, 1, 360, True)), None)
        except (ValueError, TypeError):
            raw_runtime = None
    runtime = number(raw_runtime, 1, 1440 if movie else 360, True)
    votes = number(row.get("vote_count"), 0, 2**53 - 1, True)
    rating = number(row.get("vote_average"), 0, 10)
    return dict(
        media_type="movie" if movie else "series",
        source_id=source_id,
        title=title,
        overview=overview,
        genres=items(row.get("genres")),
        keywords=items(row.get("keywords")),
        language=lang,
        release_date=released.isoformat(),
        status=status,
        adult=False,
        movie_runtime=runtime if movie else None,
        episode_runtime=None if movie else runtime,
        rating=rating if votes or not movie else None,
        votes=votes,
        poster=clean(row.get("poster_path")) or None,
        backdrop=clean(row.get("backdrop_path")) or None,
    ), "eligible"


def features(title, taxonomy):
    genres = set(title["genres"])
    keywords = set(title["keywords"])
    overview = title["overview"].casefold()
    emotions = {}
    for label, terms in taxonomy["emotions"].items():
        evidence = sum(
            0.45 * (t in genres)
            + 0.45 * (t in keywords)
            + 0.22 * bool(re.search(r"\b" + re.escape(t) + r"\b", overview))
            for t in terms
        )
        emotions[label] = round(min(1.0, evidence), 3)
    situations = {
        key: round(sum(emotions[t] for t in tags) / len(tags), 3)
        for key, tags in taxonomy["situations"].items()
    }
    themes = sorted((e for e in emotions if emotions[e] > 0), key=emotions.get, reverse=True)[:4]
    tags = dict.fromkeys(title["genres"] + title["keywords"][:24] + themes)
    parts = [title["title"], title["overview"], ", ".join(tags)]
    if title["media_type"] == "series":
        parts.append("Television series premise: " + title["overview"])
        if title["episode_runtime"]:
            parts.append(f"Episode runtime: {title['episode_runtime']} minutes")
    semantic = "\n".join(parts)
    return dict(
        emotions=emotions,
        situations=situations,
        semantic_text=semantic,
        family_suitability="unknown",
    )
