"""Constraint-first hybrid retrieval with transparent components and MMR."""

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

from app.catalog_exclusions import excluded as catalog_excluded
from app.core.config import BACKEND_ROOT, DEFAULT_IMAGE_BASE_URL, Settings
from app.database.catalog_repo import extract_release_year
from app.models.recommendations import RecommendationRequest
from app.recommender import learned, v3, v4, v5, v6
from app.recommender.artifacts import (
    ARTIFACTS,
    DATABASE,
    catalog,
    compatible,
    fingerprint,
    read_artifact,
    text_hashes,
)
from app.recommender.lexical import Tfidf
from app.recommender.reranker import load_reranker
from app.recommender.tone import TONE_CONTEXTS, ToneIndex, assess_tone
from app.services.images import build_image_asset
from app.services.intent import EXPERIENCES, RULES, model_index, parse_intent, positive_text
from app.services.languages import language_display_name
from app.services.mini_model import DIRECTORY, Encoder
from app.services.presentation import (
    build_heading,
    build_parsed_preferences,
    build_reason,
    format_warnings,
)

CONFIG = json.loads((BACKEND_ROOT / "config/recommendation.json").read_text())
EMOTIONS_CONFIG = json.loads((BACKEND_ROOT / "config/emotions.json").read_text())
REVIEWED = json.loads((BACKEND_ROOT / "config/reviewed_relevance.json").read_text(encoding="utf8"))
DISTRESSING_THEMES = re.compile(
    r"\b(?:sexual assault|rape|abuse|suicide|torture|murder|bereavement|"
    r"grief|domestic violence|child abuse)\b",
    re.I,
)
ENGINE_LOCK = Lock()
_INITIALIZED_ENGINES: dict[tuple[str, str, str, str | None], "Engine"] = {}


class MissingReferenceError(ValueError):
    """The selected catalog entry cannot be used as a reference."""


def title_key(title):
    return re.sub(r"[^\w]+", " ", title.casefold()).strip()


def normalize_review_media_type(value: str) -> str:
    return "series" if value in {"tv", "series"} else "movie"


REVIEW_SCORES = {
    (
        r["mood"],
        normalize_review_media_type(r["media_type"]),
        title_key(r["title"]),
        r["year"],
    ): r["score"]
    for r in REVIEWED
}
REVIEW_MOOD_ALIASES = {
    "funny": ("funny", "happy"),
    "feel-good": ("feel-good", "happy"),
    "comforting": ("comforting", "happy", "stressed"),
    "emotional": ("emotional", "sad"),
}


def family_key(title):
    return re.sub(r"\s+(?:\d+|ii|iii|iv)$", "", title_key(title.split(":")[0]))


def genre_set(values):
    """Treat TVMaze's hyphenated Science-Fiction like catalog science fiction."""
    return {value.replace("science-fiction", "science fiction") for value in values}


def _encode_query(encoder, query):
    return encoder.encode([query])[0]


@lru_cache(maxsize=4)
def experience_vectors(encoder):
    """Encode local category prototypes once per encoder."""
    labels, sentences = [], []
    for label, examples in EXPERIENCES["categories"].items():
        labels.extend([label] * len(examples))
        sentences.extend(examples)
    return labels, encoder.encode(sentences)


class Engine:
    def ranking_scores(self, scores, details, intent):
        """Extension point for offline baseline experiments."""
        return scores

    def __init__(
        self,
        database=DATABASE,
        artifacts=ARTIFACTS,
        force_lexical=False,
        rows=None,
        model_path=None,
        image_base_url=DEFAULT_IMAGE_BASE_URL,
        ranking_version=2,
    ):
        self.database = Path(database)
        self.artifacts = Path(artifacts)
        self.model_path = Path(model_path) if model_path is not None else DIRECTORY
        self.image_base_url = image_base_url
        self.ranking_version = ranking_version
        self.reranker = None
        self.reranker_failed = False
        self.rows = catalog(self.database) if rows is None else rows
        self.stamp = self.database.stat().st_mtime_ns if rows is None else None
        self.media_counts = Counter(r["media_type"] for r in self.rows)
        self.title_keys = [title_key(row["title"]) for row in self.rows]
        self.signals = None
        self.viewer_model = v5.load_model() if ranking_version in (5, 6) else None
        self.directions = {}
        self.lexical_lock = Lock()
        self.movie_index = {
            r["key"]: i for i, r in enumerate(self.rows) if r["media_type"] == "movie"
        }
        self.tone_index = ToneIndex(len(self.rows))
        self.vectors = None
        self.encoder = None
        # A refresh can reuse the vector, never the exclusions or ranked results.
        self.query_vector = lru_cache(maxsize=64)(_encode_query)
        self.notice = []
        if not force_lexical:
            try:
                manifest, vectors = read_artifact(self.artifacts)
                if (
                    not compatible(manifest)
                    or manifest["dataset_fingerprint"] != fingerprint(self.rows)
                    or manifest["identifiers"] != [r["key"] for r in self.rows]
                    or manifest["content_hashes"] != text_hashes(self.rows)
                ):
                    raise ValueError("Stale embeddings")
                if self.model_path == DIRECTORY:
                    from app.services.intent import LOCK

                    with LOCK:
                        index = model_index()
                    if index is None:
                        raise ValueError("Encoder unavailable")
                    self.encoder = index[0]
                else:
                    if not self.model_path.is_dir():
                        raise ValueError("Model directory unavailable")
                    self.encoder = Encoder(directory=self.model_path)
                self.vectors = vectors
                if ranking_version == 6:
                    self.directions = learned.load(
                        manifest["dataset_fingerprint"], vectors.shape[1]
                    )
                    if not self.directions:
                        self.notice.append("Optional V6 mood ranker unavailable or stale.")
            except (OSError, ValueError, KeyError):
                self.notice.append(
                    "Semantic artifacts unavailable or stale. Run scripts/build_embeddings.py."
                )
        self.lexical = (
            Tfidf([r["semantic_text"] for r in self.rows]) if self.vectors is None else None
        )
        self.gentle_scores = lru_cache(maxsize=3)(self._gentle_scores)
        self.experience_scores = lru_cache(maxsize=24)(self._experience_scores)

    def _mood_config(self, mood):
        settings = CONFIG["v4"]
        return settings | settings.get(mood, {})

    def _gentle_scores(self, mood):
        return v4.evidence(self.rows, self.vectors, self.encoder, mood, self._mood_config(mood))

    def _lexical_index(self):
        with self.lexical_lock:
            if self.lexical is None:
                self.lexical = Tfidf([r["semantic_text"] for r in self.rows])
            return self.lexical

    def _experience_scores(self, label):
        labels, prototypes = experience_vectors(self.encoder)
        positions = [i for i, value in enumerate(labels) if value == label]
        if not positions:
            return None
        return np.clip((self.vectors @ prototypes[positions].T).max(axis=1), 0, 1)

    def recommend(self, request: RecommendationRequest):
        if self.stamp is not None and self.database.stat().st_mtime_ns != self.stamp:
            raise ValueError("Catalog changed. Restart the API or CLI to reload its snapshot.")
        intent = parse_intent(
            request.to_intent_request(), comfort_default=self.ranking_version in (4, 5)
        )
        adaptive = self.ranking_version == 6
        target = v5.resolve(intent, request) if self.ranking_version == 5 else None
        if adaptive:
            target = v6.resolve(intent, request)
        themes = []
        if self.ranking_version in (3, 4, 5, 6):
            themes = v3.expand(intent, request, expand_happy=self.ranking_version in (4, 5))
            if self.signals is None:
                self.signals = v3.Signals(self.rows, title_key, CONFIG["v3"], self.vectors)
        warnings = list(self.notice) + list(intent.uncertainty)
        references = []
        for name in intent.reference_titles:
            key = title_key(name)
            found = [i for i, title in enumerate(self.title_keys) if title == key]
            if len(found) != 1:
                warnings.append(
                    f"Reference '{name}' has {len(found)} exact catalog matches; "
                    "specify a unique title."
                )
            else:
                references.extend(found)
        if request.similar_to:
            seed = next(
                (
                    i
                    for i, item in enumerate(self.rows)
                    if item["key"] == request.similar_to and item["adult"] == 0
                ),
                None,
            )
            if seed is None:
                raise MissingReferenceError("The selected title is unavailable in this catalog.")
            # The card identifies one exact edition, even for ambiguous titles.
            references = [seed]
            intent = intent.model_copy(
                update={"reference_titles": [self.rows[seed]["title"], *intent.reference_titles]}
            )
        gems = CONFIG["hidden_gems"]
        eligible = []
        removed = {}
        availability = set(request.available_ids) if request.available_ids is not None else None
        displayed = set(request.effective_exclude_ids()) | set(request.disliked_movie_ids)
        if request.similar_to:
            displayed.add(request.similar_to)
        displayed_titles = {
            self.title_keys[i] for i, row in enumerate(self.rows) if row["key"] in displayed
        }
        reference_names = {title_key(name) for name in intent.reference_titles}

        preferred = genre_set(intent.preferred_genres)
        if not adaptive and "funny" in intent.desired_emotions:
            preferred.add("comedy")
        excluded = genre_set(intent.excluded_genres)

        def reason(row, index):
            if catalog_excluded(row["media_type"], row.get("source_id"), row["title"]):
                return "catalog_exclusion"
            if row["adult"] != 0:
                return "adult metadata"
            if request.hidden_gems and (
                row["media_type"] != "movie"
                or not gems["min_votes"] <= (row.get("votes") or 0) <= gems["max_votes"]
                or (row.get("rating") or 0) < gems["min_rating"]
            ):
                return "hidden gems"
            if availability is not None and row["key"] not in availability:
                return "available content"
            if row["key"] in displayed or self.title_keys[index] in displayed_titles:
                return "previously displayed"
            if self.title_keys[index] in reference_names and not request.include_references:
                return "reference title"
            if intent.media_type not in (None, "both", row["media_type"]):
                return "media type"
            if intent.original_language and row["language"] != intent.original_language:
                return "original language"
            duration = (
                row["movie_runtime"] if row["media_type"] == "movie" else row["episode_runtime"]
            )
            if intent.maximum_runtime and (
                duration is None or duration <= 0 or duration > intent.maximum_runtime
            ):
                return "runtime"
            if intent.excluded_genres and (
                not row["genres"] or genre_set(row["genres"]) & excluded
            ):
                return "excluded genres"
            if preferred and not genre_set(row["genres"]) & preferred:
                return "preferred genres"
            for theme in intent.excluded_themes:
                pattern = RULES["themes"].get(theme)
                if pattern is None:
                    return "unsupported excluded theme"
                if not row["overview"] or not row["keywords"]:
                    return "unknown theme metadata"
                evidence = " ".join([row["overview"], *row["keywords"]]).casefold()
                if re.search(r"\b(?:" + pattern + r")\b", evidence):
                    return "excluded themes"
            return None

        for i, row in enumerate(self.rows):
            why = reason(row, i)
            if why:
                removed[why] = removed.get(why, 0) + 1
            else:
                eligible.append(i)
        if intent.media_type == "series" and self.media_counts.get("series", 0) == 0:
            warnings.append(
                "No series titles are currently indexed in the local catalog; "
                "only movies are available."
            )
        if intent.excluded_themes:
            warnings.append(
                "Theme screening uses supplied keywords and overview; "
                "unmentioned themes remain unknown."
            )
        if intent.watching_with == "family":
            warnings.append(
                "Family age suitability is unknown. Review content guidance before watching."
            )
        mode = "semantic" if self.vectors is not None else "tfidf"
        query = "" if request.similar_to else intent.semantic_query
        semantic = None
        if query or references:
            if self.vectors is not None:
                try:
                    parts = [self.query_vector(self.encoder, query)] if query else []
                    parts.extend(self.vectors[i] for i in references)
                    vector = np.mean(parts, axis=0)
                    vector /= max(np.linalg.norm(vector), 1e-12)
                    semantic = np.clip(self.vectors @ vector, 0, 1)
                except Exception:
                    mode = "tfidf"
                    warnings.append("Query encoder failed; using TF-IDF.")
                    if self.lexical is None:
                        self.lexical = Tfidf([r["semantic_text"] for r in self.rows])
            if mode == "tfidf":
                vector = self.lexical.vector(query)
                for i in references:
                    for term, weight in self.lexical.documents[i].items():
                        vector[term] = vector.get(term, 0) + weight
                norm = sum(v * v for v in vector.values()) ** 0.5 or 1
                semantic = self.lexical.similarities({k: v / norm for k, v in vector.items()})
        if request.similar_to:
            eligible = [i for i in eligible if semantic[i] >= CONFIG["v2"]["minimum_semantic"]]
        subject_scores = None
        if adaptive and intent.subject and eligible:
            dense = None
            if mode == "semantic":
                try:
                    topic = self.query_vector(self.encoder, "A story about " + intent.subject)
                    dense = np.clip(self.vectors @ topic, 0, 1)
                except Exception:
                    warnings.append("Subject encoder failed. Using keyword subject matches.")
            subject_scores = v6.retrieve(intent.subject, self._lexical_index(), dense, CONFIG["v6"])
        weights = CONFIG["weights"]
        rows = self.rows
        emotional_vectors = {}
        if self.vectors is not None and self.encoder is not None and intent.desired_emotions:
            try:
                for label in intent.desired_emotions:
                    values = self.experience_scores(label)
                    if values is not None:
                        emotional_vectors[label] = values
            except Exception:
                warnings.append(
                    "Emotional prototype similarity unavailable; using catalog evidence."
                )
        affinity = None
        if self.ranking_version in (4, 5, 6) and mode == "semantic" and self.encoder is not None:
            goal = "stressed" if target in ("calm", "humor") else v4.goal(intent, request)
            if goal:
                try:
                    affinity = self.gentle_scores(goal)
                except (RuntimeError, ValueError, OSError):
                    warnings.append("Mood projection unavailable. Using standard ranking.")
        scores = {}
        details = {}
        situations = list(intent.situation)
        if intent.watching_with:
            situations.append(
                "watching alone"
                if intent.watching_with == "alone"
                else "watching with " + intent.watching_with
            )
        situations = list(dict.fromkeys(situations))
        # Situation values are averages of emotional labels in this catalog.
        mapping = EMOTIONS_CONFIG["situations"]
        situations = [
            s for s in situations if not set(mapping.get(s, [])) & set(intent.desired_emotions)
        ]
        gentle = bool(set(intent.desired_emotions) & {"relaxing", "comforting", "feel-good"})
        penalize = gentle and not preferred & {"horror", "thriller", "action"}
        tones = [tone for tone in intent.tone_preferences if tone in TONE_CONTEXTS]
        text = positive_text(request.effective_text().casefold())
        specific_comfort = bool(
            intent.original_language
            or intent.maximum_runtime
            or "comedy" in preferred
            or "funny" in intent.desired_emotions
            or re.search(r"\buplifting\b", text)
        )
        preserve_comfort = (
            "comforting" in text
            or bool(intent.original_language and "comedy" in preferred)
            or intent.media_type == "series"
        )
        simple_happy = (
            not preferred
            and not intent.original_language
            and not intent.maximum_runtime
            and not intent.watching_with
            and not intent.excluded_genres
            and "heartwarming" not in intent.desired_emotions
            and "funny" not in intent.desired_emotions
        )
        soft_happy = simple_happy or bool(
            "funny" in intent.desired_emotions and intent.excluded_genres
        )
        projected = affinity is not None and (
            (goal == "sad" and (not specific_comfort or preserve_comfort))
            or (goal == "happy" and not soft_happy)
        )
        for i in eligible:
            row = rows[i]
            if (
                self.ranking_version in (4, 5)
                and intent.current_mood == "romantic"
                and "romantic" in intent.tone_preferences
            ):
                evidence = assess_tone(
                    row,
                    ["romantic"],
                    {k: float(v[i]) for k, v in emotional_vectors.items()},
                    False,
                    CONFIG["tone_evidence"],
                    expanded=True,
                )
                if evidence.score < CONFIG["tone_evidence"]["minimum"]:
                    continue
            components = {}
            if semantic is not None:
                components["semantic"] = float(semantic[i])
            if projected:
                if affinity[i] < 0:
                    continue
                components["mood"] = float(affinity[i])
            elif intent.desired_emotions:
                components["mood"] = float(
                    sum(
                        0.5 * row["emotions"].get(e, 0) + 0.5 * float(emotional_vectors[e][i])
                        if e in emotional_vectors
                        else row["emotions"].get(e, 0)
                        for e in intent.desired_emotions
                    )
                    / len(intent.desired_emotions)
                )
            if (
                self.ranking_version in (3, 4, 5, 6)
                and not projected
                and tones
                and CONFIG["tone_evidence"]["enabled"]
                and (
                    self.ranking_version in (2, 6)
                    or self.tone_index.possible(i, row["overview"], tones)
                )
            ):
                # This release has always used soft mood preferences. Keep its
                # explicit filters and blend supported synopsis evidence.
                evidence = assess_tone(
                    row,
                    tones,
                    {k: float(v[i]) for k, v in emotional_vectors.items()},
                    penalize,
                    CONFIG["tone_evidence"],
                    expanded=True,
                )
                if evidence.score >= CONFIG["tone_evidence"]["minimum"]:
                    blend = CONFIG["v3"]["synopsis_blend"]
                    components["mood"] = (1 - blend) * components.get(
                        "mood", 0
                    ) + blend * evidence.score
                elif adaptive and not evidence.conflicts:
                    backup = v6.tone_backup(
                        row,
                        tones,
                        {k: float(v[i]) for k, v in emotional_vectors.items()},
                        CONFIG["v6"],
                    )
                    if backup:
                        components["mood"] = backup
            available_situations = [s for s in situations if s in row["situations"]]
            if available_situations:
                components["situation"] = float(
                    sum(row["situations"][s] for s in available_situations)
                    / len(available_situations)
                )
            if preferred:
                components["genre"] = len(genre_set(row["genres"]) & preferred) / len(preferred)
            if row["media_type"] == "series" and not row.get("votes"):
                # TVMaze supplies a rating without a vote count. Shrink toward
                # neutral to reflect unknown confidence.
                if row["rating"] is not None:
                    components["quality"] = 0.5 + 0.4 * (row["rating"] / 10 - 0.5)
            elif row["weighted_rating"] is not None:
                components["quality"] = min(1.0, max(0.0, row["weighted_rating"] / 10))
            active = sum(weights[k] for k in components)
            base = sum(weights[k] * v for k, v in components.items()) / active if active else 0
            penalty = 0.0
            if not projected and penalize:
                penalty = CONFIG["negative_penalty"] * max(
                    row["emotions"].get("intense", 0), row["emotions"].get("dark", 0)
                )
            if not projected and self.ranking_version in (3, 4, 5, 6):
                penalty += self.context_penalty(i, intent, query)
            scores[i] = base - penalty
            details[i] = {
                "components": components,
                "weights": {k: weights[k] / active for k in components},
                "penalty": penalty,
                "score": scores[i],
            }
        scores = self.ranking_scores(scores, details, intent)
        reviewed = {}
        # Reviewed scores are also useful for explicit desired emotions. For
        # example, the review set labels Panchayat and Gullak as happy titles,
        # while a user naturally asks for them as funny Hindi series.
        if (
            self.ranking_version == 2
            and request.use_reviewed_picks
            and not intent.surprise
            and not request.hidden_gems
            and not intent.reference_titles
        ):
            review_moods = set()
            for label in [intent.current_mood, *intent.desired_emotions]:
                if label:
                    review_moods.update(REVIEW_MOOD_ALIASES.get(label, (label,)))
            for i in list(scores):
                row = rows[i]
                year = extract_release_year(row.get("release_date"))
                scores_for_title = [
                    REVIEW_SCORES.get((mood, row["media_type"], self.title_keys[i], year), 0)
                    for mood in review_moods
                ]
                score = max(scores_for_title, default=0)
                if scores_for_title and score:
                    if score < 2:
                        del scores[i]
                        continue
                    reviewed[i] = score
        v2 = CONFIG["v2"]
        if self.ranking_version in (3, 4, 5, 6):
            scores = v3.rank(
                rows,
                details,
                intent,
                request,
                self.signals,
                CONFIG,
                mode,
                themes,
                subject_scores=subject_scores,
            )
            if affinity is not None:
                v4.rerank(scores, details, self.signals, affinity, self._mood_config(goal))
                if CONFIG["v4"]["contextual"]:
                    try:
                        v4.contextualize(
                            scores,
                            details,
                            rows,
                            intent,
                            goal,
                            self.encoder,
                            self.vectors,
                            CONFIG["v4"],
                            request,
                        )
                    except (RuntimeError, ValueError, OSError):
                        warnings.append("Context scoring unavailable. Using mood scores.")
            if mode == "semantic" and target and self.encoder is not None:
                try:
                    v5.refine(
                        scores,
                        details,
                        rows,
                        self.vectors,
                        self.encoder,
                        target,
                        CONFIG["v5"],
                        request,
                    )
                except (RuntimeError, ValueError, OSError):
                    warnings.append("Viewing goal scoring unavailable.")
            if adaptive and mode == "semantic" and request.use_reviewed_picks:
                learned.adjust(
                    scores,
                    details,
                    self.vectors,
                    intent,
                    self.directions,
                    CONFIG["v6"]["learned_weight"],
                )
            if subject_scores:
                subject_scores.blend(scores, details, CONFIG["v6"], rows, intent)
            if mode == "semantic" and not (intent.surprise or intent.reference_titles):
                if self.viewer_model and not getattr(request, "similar_to", None):
                    v5.personalize(scores, details, rows, request, self.viewer_model, CONFIG["v5"])
                v3.personalize(
                    scores,
                    details,
                    request,
                    self.movie_index,
                    rows,
                    self.vectors,
                    CONFIG["v3"]["feedback"],
                    self.signals,
                )
        elif self.ranking_version == 2 and v2["enabled"]:
            scores = self.rank_v2(
                scores,
                details,
                intent,
                query,
                warnings,
                mode,
                reviewed,
                similar=bool(request.similar_to),
            )
        liked_genres = genre_set(request.liked_genres)
        if liked_genres and not intent.surprise:
            # A small lift preserves mood relevance and reviewed-score priority.
            for i in scores:
                if liked_genres & genre_set(rows[i]["genres"]):
                    scores[i] += CONFIG["liked_genre_bonus"]
                    details[i]["score"] = scores[i]
        has_reviewed = any(reviewed.values())
        pool = sorted(scores, key=lambda i: (-reviewed.get(i, 0), -scores[i], rows[i]["key"]))
        featured = None
        if intent.surprise:
            surprise_config = CONFIG["surprise"]
            pool = pool[: CONFIG["discovery_pool"]]
            if pool:
                best_relevance = scores[pool[0]]
                credible = [
                    i
                    for i in pool
                    if scores[i] >= best_relevance - surprise_config["first_pick_relevance_window"]
                    and (
                        (
                            rows[i]["media_type"] == "movie"
                            and (rows[i].get("votes") or 0) >= surprise_config["movie_min_votes"]
                            and (rows[i].get("weighted_rating") or 0)
                            >= surprise_config["movie_min_weighted_rating"]
                        )
                        or (
                            rows[i]["media_type"] == "series"
                            and (rows[i].get("rating") or 0) >= surprise_config["series_min_rating"]
                        )
                    )
                ]
                featured = credible[0] if credible else pool[0]
            rng = np.random.default_rng(request.seed)
            randomness = surprise_config["randomness"]
            # Preserve relevance; vary secondary picks only within the eligible pool.
            for i in pool:
                if i == featured:
                    continue
                scores[i] = (1 - randomness) * scores[i] + randomness * float(rng.random())
                details[i]["discovery_score"] = scores[i]
            pool.sort(key=lambda i: (-scores[i], rows[i]["key"]))
            if featured is not None:
                pool.remove(featured)
                pool.insert(0, featured)
        seen_titles = {self.title_keys[i] for i, r in enumerate(rows) if r["key"] in displayed}
        unique_pool = []
        pool_titles = set(seen_titles)
        for i in pool:
            title = self.title_keys[i]
            if title not in pool_titles:
                unique_pool.append(i)
                pool_titles.add(title)
                if len(unique_pool) == 400:
                    break
        pool = unique_pool
        window = v2["maximum_relevance_drop"]
        if adaptive and not intent.surprise:
            window = v6.relevance_window(
                scores, pool, request.limit, bool(subject_scores), window, CONFIG["v6"]
            )
        families = {i: family_key(rows[i]["title"]) for i in pool}
        genres = {i: set(rows[i]["genres"]) for i in pool}
        # Only the newest selection can increase the running redundancy maxima.
        overlap = dict.fromkeys(pool, 0.0)
        repeated = set()
        matrix = (
            self.vectors[pool] if self.vectors is not None and CONFIG["mmr_lambda"] < 1 else None
        )
        positions = {i: k for k, i in enumerate(pool)}

        selected = []
        while pool and len(selected) < request.limit:
            best = None
            best_value = -float("inf")
            diversify = bool(selected) and CONFIG["mmr_lambda"] < 1
            if diversify:
                j = selected[-1]
                if matrix is not None:
                    # Keep the original selected-by-dimension dot product order,
                    # including float32 rounding for near ties, across the batch.
                    dots = self.vectors[selected] @ matrix[:, :, None]
                    similarities = np.maximum(0, dots.max(axis=1)[:, 0])
            for i in pool:
                if intent.surprise and not selected and featured is not None and i != featured:
                    continue
                if self.ranking_version in (2, 3, 4, 5, 6) and v2["enabled"] and selected:
                    if not has_reviewed and scores[i] < max(scores[k] for k in selected) - window:
                        continue
                redundancy = 0.0
                if diversify:
                    if matrix is not None:
                        redundancy = float(similarities[positions[i]])
                    else:
                        v = self.lexical.documents[i]
                        redundancy = max(
                            sum(w * self.lexical.documents[k].get(t, 0) for t, w in v.items())
                            for k in selected
                        )
                    overlap[i] = max(
                        overlap[i], len(genres[i] & genres[j]) / max(1, len(genres[i] | genres[j]))
                    )
                    if families[i] == families[j]:
                        repeated.add(i)
                    redundancy += CONFIG["genre_repetition_penalty"] * overlap[i]
                    redundancy += CONFIG["franchise_repetition_penalty"] * (i in repeated)
                value = CONFIG["mmr_lambda"] * scores[i] - (1 - CONFIG["mmr_lambda"]) * redundancy
                if (
                    self.ranking_version in (2, 3, 4, 5, 6)
                    and intent.media_type == "both"
                    and selected
                ):
                    # A small diversity adjustment allows a competitive second
                    # media type to surface without imposing a quota.
                    if any(rows[k]["media_type"] != rows[i]["media_type"] for k in pool):
                        if all(rows[k]["media_type"] == rows[i]["media_type"] for k in selected):
                            value -= 0.025
                value += 10 * reviewed.get(i, 0)
                if value > best_value:
                    best, best_value = i, value
            if best is None:
                break
            selected.append(best)
            pool.remove(best)
            details[best]["mmr"] = best_value
            if adaptive:
                details[best]["relevance_window"] = window

        all_situations = list(
            dict.fromkeys(
                [
                    *intent.situation,
                    *(
                        [
                            "watching alone"
                            if intent.watching_with == "alone"
                            else "watching with " + intent.watching_with
                        ]
                        if intent.watching_with
                        else []
                    ),
                ]
            )
        )
        has_semantic_query = bool(query or references)
        results = []
        for i in selected:
            row = rows[i]
            explanation = build_reason(
                row=row,
                intent=intent,
                components=details[i]["components"],
                matched_situations=all_situations,
                has_semantic_query=has_semantic_query,
                reference_titles=intent.reference_titles,
            )
            if request.hidden_gems:
                evidence = f"Catalog rating {row['rating']:.1f}/10 from {row['votes']:,} votes"
                explanation = "; ".join(filter(None, [evidence, explanation]))
            release_date = row.get("release_date")
            runtime = (
                row["movie_runtime"] if row["media_type"] == "movie" else row["episode_runtime"]
            )
            poster_path = row.get("poster")
            backdrop_path = row.get("backdrop")
            results.append(
                {
                    "id": row["key"],
                    "media_type": row["media_type"],
                    "source_id": row["source_id"],
                    "source_url": (
                        f"https://www.tvmaze.com/shows/{row['source_id']}"
                        if row["media_type"] == "series"
                        else None
                    ),
                    "title": row["title"],
                    "overview": row["overview"],
                    "genres": [
                        g.replace("science-fiction", "science fiction") for g in row["genres"]
                    ],
                    "release_date": release_date,
                    "release_year": extract_release_year(release_date),
                    "rating": row["rating"],
                    "vote_count": row.get("votes"),
                    "movie_runtime": row["movie_runtime"],
                    "episode_runtime": row["episode_runtime"],
                    "runtime": runtime,
                    "original_language": row["language"],
                    "language": row["language"],
                    "language_name": language_display_name(row["language"]),
                    "poster_path": poster_path,
                    "backdrop_path": backdrop_path,
                    "poster": build_image_asset(poster_path, "poster", self.image_base_url),
                    "backdrop": build_image_asset(backdrop_path, "backdrop", self.image_base_url),
                    "reason": explanation,
                    "explanation": explanation,
                    "debug": {**details[i], "weights": details[i]["weights"].copy()},
                }
            )
        if len(results) < request.limit:
            warnings.append(
                "Fewer relevant distinct titles than requested. Optionally change "
                + ", ".join(removed or {"catalog coverage": 0})
                + " or clear displayed history."
            )
        return {
            "mode": mode,
            "ranking_version": self.ranking_version,
            "feedback_model_loaded": bool(self.viewer_model and self.viewer_model["genres"]),
            "heading": (
                f"More like {intent.reference_titles[0]}"
                if request.similar_to
                else "Hidden gems"
                if request.hidden_gems
                else build_heading(intent)
            ),
            "parsed_preferences": build_parsed_preferences(intent).model_dump(),
            "intent": intent.model_dump(),
            "eligible": len(eligible),
            "filtered": removed,
            "warnings": format_warnings(warnings),
            "results": results,
        }

    def context_penalty(self, i, intent, query):
        """Keep the release's existing gentle and emotional safeguards across versions."""
        penalty = 0.0
        config = CONFIG["v2"]
        gentle = bool(set(intent.desired_emotions) & {"relaxing", "comforting", "feel-good"})
        requested_intensity = bool(
            set(intent.desired_emotions) & {"dark", "intense", "suspenseful"}
            or set(intent.preferred_genres) & {"crime", "horror", "thriller", "war", "action"}
        )
        if (
            gentle
            and not requested_intensity
            and DISTRESSING_THEMES.search(self.rows[i]["overview"])
        ):
            # This is a soft penalty for documented themes. It does not
            # certify a title as safe or infer an ending.
            if not DISTRESSING_THEMES.search(query):
                penalty += config["gentle_theme_penalty"]
        if (
            self.rows[i]["media_type"] == "series"
            and gentle
            and not set(intent.preferred_genres) & {"crime", "horror", "thriller", "action"}
            and genre_set(self.rows[i]["genres"])
            & {"crime", "horror", "thriller", "war", "medical"}
        ):
            penalty += 0.18
        if intent.desired_emotions == ["emotional"] and not intent.preferred_genres:
            row = self.rows[i]
            # Drama is a useful catalog cue for an emotional story, but
            # remains soft because genre metadata is not a tone label.
            if "drama" not in genre_set(row["genres"]):
                penalty += config["emotional_non_drama_penalty"]
            if row["media_type"] == "movie":
                if row["rating"] is None or row["rating"] < 6.5:
                    penalty += config["emotional_weak_rating_penalty"]
                if (row.get("votes") or 0) < 50:
                    penalty += config["emotional_low_vote_penalty"]
        return penalty

    def rank_v2(
        self, scores, details, intent, query, warnings, mode, reviewed=None, *, similar=False
    ):
        """Retrieve a bounded pool, then optionally score query/title pairs."""
        config = CONFIG["v2"]
        retrieved = {}
        for i in scores:
            weights = (
                config["series_weights"]
                if self.rows[i]["media_type"] == "series"
                else config["weights"]
            )
            if similar:
                weights = config["similar_weights"]
            c = details[i]["components"]
            if mode == "semantic" and query and c.get("semantic", 0) < config["minimum_semantic"]:
                if c.get("mood", 0) < config["minimum_mood"]:
                    continue
            # Genre is explicit and already enforced as a hard filter. Include
            # its match with situation evidence without counting it twice.
            context = [c[k] for k in ("situation", "genre") if k in c]
            values = {k: c[k] for k in ("mood", "semantic", "quality") if k in c}
            if context:
                values["situation"] = sum(context) / len(context)
            active = sum(weights[k] for k in values)
            base = sum(weights[k] * v for k, v in values.items()) / active if active else 0
            penalty = details[i]["penalty"]
            penalty += self.context_penalty(i, intent, query)
            details[i]["penalty"] = penalty
            retrieved[i] = base - penalty
            details[i]["weights"] = {k: weights[k] / active for k in values} if active else {}
        reviewed = reviewed or {}
        pool = sorted(
            retrieved, key=lambda i: (-reviewed.get(i, 0), -retrieved[i], self.rows[i]["key"])
        )
        unique = []
        seen = set()
        for i in pool:
            if self.title_keys[i] not in seen:
                unique.append(i)
                seen.add(self.title_keys[i])
                if len(unique) >= config["retrieval_candidates"]:
                    break
        pool = unique
        result = {i: retrieved[i] for i in pool}
        if config["cross_encoder"] and query and pool and not self.reranker_failed:
            try:
                if self.reranker is None:
                    self.reranker = load_reranker()
                shortlist = pool[: config["rerank_candidates"]]
                contextual = self.reranker.score(
                    query, [self.rows[i]["semantic_text"] for i in shortlist]
                )
                reranked = {}
                for i, value in zip(shortlist, contextual, strict=True):
                    weights = (
                        config["series_weights"]
                        if self.rows[i]["media_type"] == "series"
                        else config["weights"]
                    )
                    c = details[i]["components"]
                    c["contextual"] = float(value)
                    values = {
                        k: c[k] for k in ("mood", "semantic", "quality", "contextual") if k in c
                    }
                    context = [c[k] for k in ("situation", "genre") if k in c]
                    if context:
                        values["situation"] = sum(context) / len(context)
                    active = sum(weights[k] for k in values)
                    reranked[i] = (
                        sum(weights[k] * v for k, v in values.items()) / active
                        - details[i]["penalty"]
                    )
                    details[i]["weights"] = {k: weights[k] / active for k in values}
                result = reranked
            except Exception:
                self.reranker_failed = True
                warnings.append("Cross-encoder unavailable. Using semantic retrieval.")
        for i, score in result.items():
            details[i]["score"] = score
        return result


@lru_cache(maxsize=1)
def _engine():
    engine = Engine(ranking_version=CONFIG["active_version"])
    _INITIALIZED_ENGINES[
        (
            str(DATABASE.resolve()),
            str(ARTIFACTS.resolve()),
            str(DIRECTORY.resolve()),
            DEFAULT_IMAGE_BASE_URL,
        )
    ] = engine
    return engine


def get_engine():
    with ENGINE_LOCK:
        return _engine()


def get_engine_for_settings(settings: Settings) -> Engine:
    key = (
        str(settings.database_path.resolve()),
        str(settings.embeddings_path.resolve()),
        str(settings.model_path.resolve()),
        settings.image_base_url,
    )
    default_key = (
        str(DATABASE.resolve()),
        str(ARTIFACTS.resolve()),
        str(DIRECTORY.resolve()),
        DEFAULT_IMAGE_BASE_URL,
    )
    if key == default_key:
        return get_engine()
    with ENGINE_LOCK:
        cached = _INITIALIZED_ENGINES.get(key)
        if cached is None:
            cached = Engine(
                ranking_version=CONFIG["active_version"],
                database=settings.database_path,
                artifacts=settings.embeddings_path,
                model_path=settings.model_path,
                image_base_url=settings.image_base_url,
            )
            _INITIALIZED_ENGINES[key] = cached
        return cached


def peek_loaded_engine(settings: Settings) -> Engine | None:
    key = (
        str(settings.database_path.resolve()),
        str(settings.embeddings_path.resolve()),
        str(settings.model_path.resolve()),
        settings.image_base_url,
    )
    return _INITIALIZED_ENGINES.get(key)
