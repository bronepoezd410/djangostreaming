"""Rank public candidates locally. Never send account signals to the encoder."""
import re
from collections import Counter

from django.db.models import Count, Avg

from rest_framework import serializers
from rest_framework.response import Response

from .catalog import catalog_queryset
from .models import Rating, WatchHistory
from .rag import ContextView, RetrievalUnavailable, corpus_rows, retrieve_rows
from .serializers import FilmCardSerializer

MOODS = {
    "Уютное": {"уютная", "душевная", "тёплая", "нежная", "лёгкая"},
    "Весёлое": {"весёлая", "озорная", "ироничная", "забавная"},
    "Напряжённое": {"напряжённая", "тревожная", "захватывающая"},
    "Романтическое": {"романтическая", "нежная", "трогательная"},
    "Мрачное": {"мрачная", "зловещая", "суровая"},
    "Загадочное": {"загадочная", "мистическая", "таинственная"},
}


class Selection(serializers.Serializer):
    query = serializers.CharField(max_length=200, allow_blank=True, default="")
    mood = serializers.ChoiceField(choices=list(MOODS), allow_blank=True, default="")
    genres = serializers.ListField(child=serializers.CharField(max_length=255), max_length=50, default=list)
    minutes = serializers.IntegerField(min_value=0, max_value=300, default=300)
    personalized = serializers.BooleanField(default=True)
    unseen = serializers.BooleanField(default=False)
    limit = serializers.IntegerField(min_value=1, max_value=10, default=5)


def features(row):
    return {(field, value) for field in ("genres", "tags", "atmosphere") for value in row.get(field, [])}


def profile(user, rows, personalized, unseen):
    if not (personalized or unseen):
        return {}, set()
    ratings = dict(Rating.objects.filter(user=user).values_list("film__metadata__qid", "rating"))
    history = WatchHistory.objects.filter(user=user).order_by("-watched_at")
    seen = set(ratings)
    if unseen:
        seen.update(history.values_list("film__metadata__qid", flat=True))
    weights = Counter()
    if personalized:
        signals = {key: max(-1, min(1, (float(value) - 6) / 3)) for key, value in ratings.items()}
        for key, position, duration in history.values_list("film__metadata__qid", "position", "duration")[:50]:
            if duration and position >= duration * .8:
                signals.setdefault(key, .3)
        for key, weight in signals.items():
            if key in rows and weight:
                for feature in features(rows[key]):
                    weights[feature] += weight
    return weights, seen


def recommend(user, *, query, mood, genres, minutes, personalized, unseen, limit):
    rows = {r["id"]: r for r in corpus_rows("films")}
    weights, excluded = profile(user, rows, personalized, unseen)
    candidates = {key: row for key, row in rows.items()
                  if key not in excluded and set(genres).issubset(row["genres"])
                  and (minutes == 300 or row["duration"] <= minutes)}
    if not candidates:
        return [], {}, False
    fallback = False
    order = list(rows)
    if query or mood:
        try:
            order, _ = retrieve_rows("films", rows, query or mood + " кино", len(rows))
        except RetrievalUnavailable:
            fallback = True

    popularity = {}
    if not (query or mood) or fallback:
        votes = Rating.objects.values("film__metadata__qid").annotate(n=Count("pk"), mean=Avg("rating"))
        popularity = {v["film__metadata__qid"]: .1 * float(v["mean"]) / 10 * v["n"] / (5 + v["n"])
                      for v in votes}
    terms = set(re.findall(r"\w{4,}", query.casefold())) if fallback else set()
    ranked = []
    for key in order:
        if key not in candidates:
            continue
        row = rows[key]
        reasons = []
        # Rank among eligible titles only. Bound the influence of a long rating history.
        score = 1 / (1 + len(ranked) / 8) if (query or mood) and not fallback else popularity.get(key, 0)
        if terms:
            score += sum(term in row["text"].casefold() for term in terms) / len(terms)
        if query and query.casefold() in row["title"].casefold():
            score += 1
            reasons.append("Совпадение названия")
        matches = sorted(MOODS.get(mood, set()).intersection(row.get("atmosphere", [])))
        if matches:
            score += .55 if query else 1.1
            reasons.append(matches[0].capitalize() + " атмосфера")
        shared = sorted((weights[f], f[1]) for f in features(row) if weights.get(f))
        affinity = sum(value / (1 + abs(value)) for value, _ in shared)
        score += .35 * affinity / (1 + abs(affinity))
        if affinity > 0:
            reasons.append("По вашим вкусам · " + shared[-1][1])
        if not reasons:
            reasons = (row.get("tags") or row["genres"])[:2]
        ranked.append((key, score, reasons))
    ranked.sort(key=lambda item: -item[1])
    top = ranked[:limit]
    return [key for key, _, _ in top], {key: reasons for key, _, reasons in top}, fallback


class Recommendations(ContextView):
    def post(self, request):
        form = Selection(data=request.data)
        form.is_valid(raise_exception=True)
        keys, reasons, fallback = recommend(request.user, **form.validated_data)
        films = catalog_queryset({}, compact=True).filter(metadata__qid__in=keys)
        by_key = {film.catalog_qid: film for film in films}
        cards = [dict(FilmCardSerializer(by_key[key], context={"request": request}).data,
                      reasons=reasons[key]) for key in keys if key in by_key]
        return Response({"results": cards, "fallback": fallback},
                        headers={"Cache-Control": "private, no-store"})
