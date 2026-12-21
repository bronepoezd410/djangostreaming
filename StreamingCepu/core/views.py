import json
import logging
from urllib.parse import urlsplit
from uuid import uuid4

import requests
from axes.handlers.proxy import AxesProxyHandler
from django.core.exceptions import ValidationError as DjangoValidationError
from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone
from rest_framework.decorators import action
from .serializers import ProgressInput
from .catalog import FilmQuery, FilmPagination, catalog_queryset, review_queryset
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import APIException, AuthenticationFailed, ValidationError
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .sessions import check_origin, session_response
from .models import Comment, Film, Genre, Rating, WatchHistory
from .serializers import (CommentSerializer, FilmSerializer, FilmCardSerializer, GenreSerializer, RatingSerializer,
                          RegisterSerializer, UserSerializer, WatchHistorySerializer)

logger = logging.getLogger(__name__)  


@csrf_exempt
def csp_report(request):
    """Логирование CSP-нарушений."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        if int(request.META.get("CONTENT_LENGTH") or 0) > 16384:
            return JsonResponse({"error": "Report too large"}, status=413)
        report = json.loads(request.body)
        directive = report["csp-report"].get("violated-directive", "unknown")
        if not isinstance(directive, str):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"error": "Invalid report"}, status=400)
    logger.warning("CSP нарушение %r", directive.split(" ", 1)[0][:48])
    return JsonResponse({"status": "reported"})


class CatalogPermission(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or request.user.is_staff


def captcha_score(request, action):
    if request.data.get("browser_session") is True:
        check_origin(request)
        if settings.DEBUG and settings.LOCAL_DEMO:
            return None
    token = request.data.get("recaptcha_token")
    if not token:
        raise ValidationError({"error": "Пожалуйста, пройдите проверку reCAPTCHA"})
    if not settings.RECAPTCHA_PRIVATE_KEY:
        raise CaptchaUnavailable()
    try:
        result = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={"secret": settings.RECAPTCHA_PRIVATE_KEY, "response": token,
                  "remoteip": request.META.get("REMOTE_ADDR")},
            timeout=(3, 5),
        )
        result.raise_for_status()
        data = result.json()
    except (requests.RequestException, ValueError):
        raise CaptchaUnavailable() from None
    if not isinstance(data, dict):
        raise CaptchaUnavailable()
    score = data.get("score")
    if (data.get("success") is not True or type(score) not in (int, float)
            or not 0.5 <= score <= 1 or data.get("action") != action
            or data.get("hostname") != urlsplit(settings.FRONTEND_ORIGIN).hostname):
        raise CaptchaRejected(score)
    return score


class CaptchaRejected(APIException):
    status_code = 400

    def __init__(self, score):
        super().__init__("Проверка reCAPTCHA не пройдена.")
        self.detail = {"error": str(self.detail), "recaptcha_score": score if type(score) in (float, int) else 0}


class CaptchaUnavailable(APIException):
    status_code = 503
    default_detail = {"error": "Сервис reCAPTCHA временно недоступен. Повторите попытку позже."}


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        score = captcha_score(request, "login")
        credentials = {"username": request.data.get("username", "")}
        if AxesProxyHandler.is_locked(request._request, credentials):
            return lockout_response(request)
        try:
            response = super().post(request, *args, **kwargs)
        except AuthenticationFailed:
            if AxesProxyHandler.is_locked(request._request, credentials):
                return lockout_response(request)
            raise
        response.data["recaptcha_score"] = score
        return session_response(request, response)


def lockout_response(request, credentials=None, *args, **kwargs):
    return JsonResponse({"error": "Слишком много попыток входа. Попробуйте снова через час."}, status=403)


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    score = captcha_score(request, "register")
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    refresh = RefreshToken.for_user(user)
    response = Response({"message": "Регистрация успешна!", "access": str(refresh.access_token),
                     "refresh": str(refresh), "recaptcha_score": score}, status=201)
    return session_response(request, response)


class UserAvatarUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    @staticmethod
    def replace(user, avatar):
        profile = user.profile
        old = profile.avatar
        profile.avatar = avatar
        profile.save(update_fields=["avatar"])
        if old and old.name.startswith(f"avatars/user_{user.pk}/") and old.name != profile.avatar.name:
            transaction.on_commit(lambda: old.storage.delete(old.name))
        return Response({"avatar": profile.avatar.url})

    def put(self, request):
        upload = request.FILES.get("avatar")
        if not upload or upload.size > 5 * 1024 * 1024:
            raise ValidationError({"error": "Выберите изображение до 5 МБ."})
        try:
            image = serializers.ImageField().run_validation(upload)
        except DjangoValidationError as exc:
            raise ValidationError({"avatar": exc.messages}) from exc
        allowed = {"PNG": "png", "JPEG": "jpg", "GIF": "gif", "WEBP": "webp"}
        extension = allowed.get(image.image.format)
        if not extension or image.image.width * image.image.height > 16000000:
            raise ValidationError({"error": "Неподдерживаемый формат или размер изображения."})
        image.name = f"{uuid4().hex}.{extension}"
        return self.replace(request.user, image)

    def delete(self, request):
        return self.replace(request.user, "avatars/default.png")


class UserProfileView(UserAvatarUpdateView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def put(self, request):
        fields = {key: request.data[key] for key in ("username", "email", "first_name", "last_name")
                  if key in request.data}
        serializer = UserSerializer(request.user, data=fields, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        return super().put(request)


class UserReviewsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        reviews = review_queryset().filter(user_id=user_id)
        serializer = RatingSerializer(reviews, many=True, context={'request': request})
        return Response(serializer.data)
        

class FilmViewSet(viewsets.ModelViewSet):
    def retrieve(self, request, *args, **kwargs):
        from .knowledge import guides_for

        film = self.get_object()
        data = self.get_serializer(film).data
        if film.catalog_qid:
            data["guides"] = [
                dict(title=g["title"], description=g["description"],
                     items=[i for i in g["items"] if i["qid"] != film.catalog_qid])
                for g in guides_for(film.catalog_qid)
            ]
        return Response(data)

    permission_classes = [CatalogPermission]
    queryset = Film.objects.all()
    serializer_class = FilmSerializer
    filter_backends = []
    pagination_class = FilmPagination

    def get_serializer_class(self):
        if self.action == "list" and self.request.query_params.get("compact") == "1":
            return FilmCardSerializer
        return FilmSerializer

    def get_queryset(self):
        if self.action == "retrieve":
            # A single object needs no pagination, filters or per-list sorting.
            return catalog_queryset({}, detail=True)
        if self.action != "list":
            return super().get_queryset()
        form = FilmQuery(data=self.request.query_params)
        form.is_valid(raise_exception=True)
        return catalog_queryset(form.validated_data, compact=self.get_serializer_class() is FilmCardSerializer)


class GenreViewSet(viewsets.ModelViewSet):
    permission_classes = [CatalogPermission]
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer

class CommentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, film_id):
        film = get_object_or_404(Film, pk=film_id)
        serializer = CommentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, film=film)
        return Response(serializer.data, status=201)


class CommentUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, comment_id):
        try:
            return Comment.objects.get(id=comment_id)
        except Comment.DoesNotExist:
            return None

    def put(self, request, comment_id, film_id=None):
        comment = self.get_object(comment_id)
        if not comment or (film_id is not None and comment.film_id != film_id):
            return Response({"detail": "Комментарий не найден."}, status=status.HTTP_404_NOT_FOUND)
        if comment.user_id != request.user.pk:
            return Response({"detail": "Вы не можете редактировать чужой комментарий."}, status=status.HTTP_403_FORBIDDEN)

        serializer = CommentSerializer(comment, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, comment_id, film_id=None):
        comment = self.get_object(comment_id)
        if not comment or (film_id is not None and comment.film_id != film_id):
            return Response({"detail": "Комментарий не найден."}, status=status.HTTP_404_NOT_FOUND)
        if comment.user_id != request.user.pk:
            return Response({"detail": "Вы не можете удалить чужой комментарий."}, status=status.HTTP_403_FORBIDDEN)

        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class CommentListView(APIView):
    permission_classes = [AllowAny]
    def get(self, request, film_id):
        comments = Comment.objects.select_related("user__profile").only(
            "id", "user_id", "film_id", "text", "created_at", "user__username", "user__profile__avatar"
        ).filter(
            film_id=film_id
        ).order_by("-created_at", "-pk")
        serializer = CommentSerializer(comments, many=True, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
        
class RatingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, film_id):
        logger.info(f"Получен запрос на получение отзывов для фильма {film_id}")
        ratings = review_queryset().filter(film_id=film_id)
        serializer = RatingSerializer(ratings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, film_id):
        if not request.user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        data = request.data.copy()
        data["film_id"] = film_id

        serializer = RatingSerializer(data=data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RatingUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, film_id, id):
        try:
            return Rating.objects.get(film_id=film_id, id=id)
        except Rating.DoesNotExist:
            return None

    def put(self, request, film_id, id):
        rating = self.get_object(film_id, id)
        if not rating:
            return Response({"detail": "Отзыв не найден."}, status=status.HTTP_404_NOT_FOUND)

        if rating.user_id != request.user.pk:
            return Response({"detail": "Вы не можете редактировать чужие отзывы."}, status=status.HTTP_403_FORBIDDEN)

        data = request.data.copy()
        data["film_id"] = film_id

        serializer = RatingSerializer(rating, data=data, context={'request': request}, partial=False)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class RatingDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, film_id, id):
        try:
            # Находим отзыв по film_id и id
            rating = Rating.objects.get(id=id, film_id=film_id, user=request.user)
            rating.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Rating.DoesNotExist:
            return Response(
                {"detail": "Отзыв не найден или у вас нет прав на его удаление."},
                status=status.HTTP_404_NOT_FOUND
            )

class WatchHistoryViewSet(viewsets.ModelViewSet):
    queryset = WatchHistory.objects.all()
    serializer_class = WatchHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (self.queryset.filter(user=self.request.user).select_related("film")
                .defer("film__video", "film__video_path_encrypted", "film__description")
                .order_by("-watched_at", "-pk"))

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        row, created = WatchHistory.objects.get_or_create(
            user=request.user, film=serializer.validated_data["film"])
        return Response(self.get_serializer(row).data, status=201 if created else 200)

    def update(self, request, *args, **kwargs):
        row = self.get_object()
        if str(request.data.get("film", row.film_id)) != str(row.film_id):
            raise ValidationError("Нельзя менять фильм в истории.")
        return Response(self.get_serializer(row).data)

    @action(detail=False)
    def preferences(self, request):
        genres = (Genre.objects.filter(film__rating_set__user=request.user)
                  .values("id", "name").annotate(votes=Count("film"), mean=Avg("film__rating_set__rating"))
                  .order_by("-mean", "-votes", "id"))
        return Response(list(genres))

    @action(detail=False, methods=["get", "put"], url_path=r"progress/(?P<film_id>[0-9]+)")
    @transaction.atomic
    def progress(self, request, film_id):
        film = get_object_or_404(Film.objects.only("pk"), pk=film_id)
        rows = self.get_queryset().filter(film=film)
        if request.method == "GET":
            row = rows.first()
            return Response(self.get_serializer(row).data if row else {"revision": 0, "position": 0, "duration": 0})
        form = ProgressInput(data=request.data)
        form.is_valid(raise_exception=True)
        values = form.validated_data
        version = values.pop("revision")
        if version == 0:
            WatchHistory.objects.get_or_create(user=request.user, film=film)
        if not rows.order_by().filter(revision=version).update(
                **values, revision=version + 1, watched_at=timezone.now()):
            return Response({"detail": "Позиция уже изменена."}, status=409)
        return Response(self.get_serializer(rows.get()).data)
