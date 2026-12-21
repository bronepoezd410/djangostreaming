"""Read paths shared by the catalog, film details and reviews."""
from django.core.paginator import Paginator
from django.db import connection
from django.utils.functional import cached_property
from django.db.models import Avg, Count, Exists, F, OuterRef, Prefetch, Subquery
from rest_framework import serializers
from rest_framework.pagination import PageNumberPagination

from .models import Film, FilmGenre, Rating


class FilmPaginator(Paginator):
    @cached_property
    def count(self):
        # Sorting by votes adds a GROUP BY; the page count needs only filters.
        source = getattr(self.object_list, "count_source", None)
        return source.count() if source is not None else super().count


class FilmPagination(PageNumberPagination):
    django_paginator_class = FilmPaginator
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_page_size(self, request):
        if "page" not in request.query_params and "page_size" not in request.query_params:
            return None  # Existing clients expect an array.
        return super().get_page_size(request) or 20


class FilmQuery(serializers.Serializer):
    duration = serializers.IntegerField(min_value=0, max_value=2147483647, required=False)
    duration__lte = serializers.IntegerField(min_value=0, max_value=2147483647, required=False)
    search = serializers.CharField(max_length=255, required=False, allow_blank=True)
    genres = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    ordering = serializers.ChoiceField(
        choices=["average_rating", "-average_rating", "-popularity", "title", "-title",
                 "release_date", "-release_date", "duration", "-duration", "id", "-id"],
        required=False,
    )
    compact = serializers.ChoiceField(choices=["0", "1"], required=False)
    page_size = serializers.IntegerField(min_value=1, max_value=100, required=False)

    def validate_genres(self, value):
        terms = list(dict.fromkeys(part.strip() for part in value.split(",") if part.strip()))
        if len(terms) > 30 or any(t.isdecimal() and len(t) > 18 for t in terms):
            raise serializers.ValidationError("Invalid genre list")
        return terms


def review_queryset():
    return Rating.objects.annotate(cover_qid=F("film__metadata__qid")).select_related("film", "user__profile").only(
        "id", "film_id", "user_id", "rating", "comment", "rated_at",
        "film__title", "film__image", "user__username", "user__profile__avatar",
    )


def film_reviews(queryset):
    return queryset.select_related("user__profile").only(
        "id", "film_id", "user_id", "rating", "comment", "rated_at",
        "user__username", "user__profile__avatar",
    ).order_by("pk")


def catalog_queryset(params, *, compact=False, detail=False):
    films = Film.objects.defer("video", "video_path_encrypted").annotate(catalog_qid=F("metadata__qid"))
    for field in ("duration", "duration__lte"):
        if field in params:
            films = films.filter(**{field: params[field]})
    for term in params.get("search", "").split():
        films = films.filter(title__icontains=term)
    for genre in params.get("genres", []):
        links = FilmGenre.objects.filter(film_id=OuterRef("pk"))
        if genre.isdecimal():
            links = links.filter(genre_id=int(genre))
        else:
            links = links.filter(genre__name=genre)
        films = films.filter(Exists(links))

    # Group only the rating keys, never descriptions, media paths or genre joins.
    scores = (Rating.objects.filter(film_id=OuterRef("pk")).order_by()
              .values("film_id").annotate(mean=Avg("rating")).values("mean"))
    films = films.annotate(avg_rating=Subquery(scores))
    if detail:
        return films
    films = films.prefetch_related(
        Prefetch("genres", to_attr="catalog_genres")
    )
    if compact:
        films = films.defer("release_date")
    else:
        reviews = film_reviews(Rating.objects.all())
        films = films.prefetch_related(Prefetch("rating_set", queryset=reviews, to_attr="catalog_reviews"))
    sort = params.get("ordering", "id")
    if sort == "-popularity":
        if connection.features.allows_group_by_selected_pks:
            # Genre filters use EXISTS, so each rating contributes exactly once.
            ranked = films.annotate(avg_rating=Avg("rating_set__rating")).alias(
                votes=Count("rating_set__rating")
            ).order_by("-votes", "-avg_rating", "pk")
            ranked.count_source = films
            return ranked
        votes = (Rating.objects.filter(film_id=OuterRef("pk")).order_by()
                 .values("film_id").annotate(total=Count("pk")).values("total"))
        return films.alias(votes=Subquery(votes)).order_by(
            F("votes").desc(nulls_last=True), F("avg_rating").desc(nulls_last=True), "pk"
        )
    if sort.lstrip("-") == "average_rating":
        direction = F("avg_rating").desc if sort.startswith("-") else F("avg_rating").asc
        return films.order_by(direction(nulls_last=True), "pk")
    return films.order_by(sort, "pk")
