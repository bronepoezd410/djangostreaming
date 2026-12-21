from decimal import Decimal
from rest_framework import serializers
from .models import Film, Genre, Comment, WatchHistory, Rating, FilmGenre
from .catalog import film_reviews
from .knowledge import ENTRIES, enrichment
from django.urls import reverse
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import User
import re
from django.utils import timezone
from django.db.models import Avg  
import bleach


class UserSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(source="profile.avatar", read_only=True)
    class Meta:
        model = User
        read_only_fields = ["id", "date_joined", "is_active", "last_login"]
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'date_joined', 'is_active', 'last_login', 'avatar']


class RatingSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        qid = getattr(instance, "cover_qid", None) or getattr(instance.film, "catalog_qid", None)
        if not data["film_poster"] and qid in ENTRIES and ENTRIES[qid]["title"] == data["film_title"]:
            path = reverse("catalog-cover", args=[qid])
            request = self.context.get("request")
            data["film_poster"] = request.build_absolute_uri(path) if request else path
        return data

    rating = serializers.DecimalField(max_digits=4, decimal_places=2, min_value=Decimal(1), max_value=Decimal(10))
    user_id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    avatar = serializers.SerializerMethodField()
    film_id = serializers.IntegerField()
    film_title = serializers.CharField(source="film.title", read_only=True)
    film_poster = serializers.ImageField(source="film.image", read_only=True)

    class Meta:
        model = Rating
        fields = ['id', 'film_id', 'film_title', 'film_poster', 'user_id', 'username', 'avatar', 'rating', 'comment', 'rated_at']

    def get_avatar(self, obj):
        profile = getattr(obj.user, 'profile', None)
        if profile and profile.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(profile.avatar.url)
            return profile.avatar.url
        return None  

    def create(self, validated_data):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError("Пользователь не аутентифицирован")

        film_id = validated_data.pop('film_id')
        try:
            film = Film.objects.only("id", "title", "image").get(id=film_id)
        except Film.DoesNotExist:
            raise serializers.ValidationError("Фильм с указанным ID не существует")

        rating, created = Rating.objects.get_or_create(
            film=film,
            user=request.user,
            defaults=validated_data,
        )
        if not created:
            raise serializers.ValidationError({"rating": "Оценка уже есть. Обновите страницу и измените отзыв."})
        return rating

    def update(self, instance, validated_data):
        if validated_data.get('film_id') == instance.film_id:
            validated_data.pop('film_id')
        if 'film_id' in validated_data:
            film_id = validated_data.pop('film_id')
            try:
                film = Film.objects.only("id", "title", "image").get(id=film_id)
                instance.film = film
            except Film.DoesNotExist:
                raise serializers.ValidationError("Фильм с указанным ID не существует")

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.rated_at = timezone.now()
        instance.save()
        return instance


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = '__all__'

class CatalogListSerializer(serializers.ListSerializer):
    """Use prefetched lists on reads and regular relations after creating or editing a film."""

    def get_attribute(self, instance):
        attr = "catalog_" + self.field_name
        if hasattr(instance, attr):
            return getattr(instance, attr)
        if self.field_name == "reviews":
            return film_reviews(instance.rating_set.all())
        return super().get_attribute(instance)


class FilmSerializer(serializers.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        info = enrichment(instance)
        if info and not data.get("image"):
            path = reverse("catalog-cover", args=[instance.catalog_qid])
            request = self.context.get("request")
            data["image"] = request.build_absolute_uri(path) if request else path
        if info and "release_date" in data:
            data.update(info)
        return data

    genres = CatalogListSerializer(child=GenreSerializer(), read_only=True)
    reviews = CatalogListSerializer(child=RatingSerializer(), read_only=True, source="rating_set")
    average_rating = serializers.SerializerMethodField()
    video_url = serializers.SerializerMethodField()

    class Meta:
        model = Film
        fields = ["id", "title", "description", "release_date", "duration", "image",
                  "genres", "reviews", "average_rating", "video_url", "video"]
        extra_kwargs = {"video": {"write_only": True, "required": False}}

    def get_average_rating(self, obj):
        if hasattr(obj, "avg_rating"):
            avg = obj.avg_rating
        else:
            avg = obj.rating_set.aggregate(Avg("rating"))["rating__avg"]
        return round(avg, 2) if avg is not None else None

    def get_video_url(self, obj):
        request = self.context.get('request')
        if request:
            url = request.build_absolute_uri(f'/api/films/{obj.id}/video/')
            return url
        return None



class FilmCardSerializer(FilmSerializer):
    class Meta(FilmSerializer.Meta):
        fields = ["id", "title", "description", "image", "duration", "genres", "average_rating"]


class FilmGenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = FilmGenre
        fields = ['film', 'genre']

class CommentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'user', 'username', 'avatar', 'film', 'text', 'created_at']
        read_only_fields = ['id', 'created_at', 'username', 'avatar', 'user', 'film']

    def validate_text(self, value):
        # Очищаем HTML-теги, разрешая только безопасные
        return bleach.clean(value, tags=[], strip=True)

    def get_avatar(self, obj):
        profile = getattr(obj.user, 'profile', None)
        if profile and profile.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(profile.avatar.url)
            return profile.avatar.url
        return None

class WatchHistorySerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="film.title", read_only=True)
    class Meta:
        model = WatchHistory
        fields = ["id", "user", "film", "title", "watched_at", "position", "duration", "revision"]
        read_only_fields = ["user", "watched_at", "position", "duration", "revision"]
        validators = []


class ProgressInput(serializers.Serializer):
    position = serializers.IntegerField(min_value=0, max_value=86400)
    duration = serializers.IntegerField(min_value=1, max_value=86400)
    revision = serializers.IntegerField(min_value=0, max_value=2147483646)

    def validate(self, data):
        if data["position"] > data["duration"]:
            raise serializers.ValidationError("Позиция превышает длительность видео.")
        return data


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate_username(self, value):
        if not re.match(r'^[a-zA-Z0-9.@+-]+$', value):
            raise serializers.ValidationError("Имя пользователя должно содержать только латинские буквы, цифры и символы .@+-")
        return value

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Пароли не совпадают!")
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user
