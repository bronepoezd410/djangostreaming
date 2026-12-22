from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from core.playback import public_image, stream_video
from core.covers import cover
from core.assistant import SiteAssistant
from core.rag import ContextView
from core.recommendations import Recommendations
from rest_framework_simplejwt.views import TokenVerifyView
from core.sessions import LogoutView, RefreshView
from rest_framework.routers import DefaultRouter
from core.views import (
    CustomTokenObtainPairView, register, CommentCreateView, CommentListView,
    CommentUpdateDeleteView, RatingListCreateView, RatingUpdateView, RatingDeleteView,
    UserProfileView, UserAvatarUpdateView, UserReviewsView, FilmViewSet, GenreViewSet, WatchHistoryViewSet
)

from core.views import csp_report


router = DefaultRouter()
router.register(r'films', FilmViewSet)
router.register(r'genres', GenreViewSet)
router.register(r'watch-history', WatchHistoryViewSet)



urlpatterns = [
    path('api/rag/recommendations/', Recommendations.as_view(), name='recommendations'),
    path('api/rag/assistant/', SiteAssistant.as_view(), name='site-assistant'),
    path('api/rag/context/', ContextView.as_view(), name='rag-context'),
    path("api/covers/<str:qid>.svg", cover, name="catalog-cover"),
    path('admin/', admin.site.urls),
    # Токены
    path('api/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', RefreshView.as_view(), name='token_refresh'),
    path('api/token/logout/', LogoutView.as_view(), name='token_logout'),
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    path('api/register/', register, name='register'),

    # Комментарии
    path('api/films/<int:film_id>/comments/', CommentCreateView.as_view(), name='comment-create'),
    path('api/films/<int:film_id>/comments/list/', CommentListView.as_view(), name='comment-list'),
    path('api/comments/<int:comment_id>/', CommentUpdateDeleteView.as_view(), name='comment-update-delete'),
    path('api/films/<int:film_id>/comments/<int:comment_id>/', CommentUpdateDeleteView.as_view(), name='comment-update-delete'),

    # Рейтинги
    path('films/<int:film_id>/ratings/', RatingListCreateView.as_view(), name='rating-list-create'),
    path('films/<int:film_id>/ratings/<int:id>/', RatingUpdateView.as_view(), name='rating-update'),
    path('films/<int:film_id>/ratings/<int:id>/delete/', RatingDeleteView.as_view(), name='rating-delete'),

    # Профиль
    path('api/profile/', UserProfileView.as_view(), name='user-profile'),
    path('api/profile/avatar/', UserAvatarUpdateView.as_view(), name='profile-avatar'),
    path('api/user/<int:user_id>/reviews/', UserReviewsView.as_view(), name='user-reviews'),

    # Стриминг видео
    path('api/films/<int:video_id>/video/', stream_video, name='stream_video'),

    path('csp-report/', csp_report, name='csp_report'),

    # Router после всех маршрутов
    path('api/', include(router.urls)),
]

if settings.DEBUG:
    urlpatterns.append(path("media/<path:path>", public_image))
