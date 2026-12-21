"""Keep the long-lived browser token out of JavaScript. Retain the JSON API for other clients."""
from django.conf import settings
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView

COOKIE = "stream_refresh"
COOKIE_PATH = "/api/token/"


def check_origin(request):
    if request.headers.get("Origin") != settings.FRONTEND_ORIGIN:
        raise PermissionDenied("Недопустимый источник запроса.")


def session_response(request, response):
    response["Cache-Control"] = "no-store"
    if request.data.get("browser_session") is True:
        check_origin(request)
        refresh = response.data.pop("refresh")
        response.set_cookie(
            COOKIE, refresh, path=COOKIE_PATH, httponly=True, secure=request.is_secure(),
            samesite="Strict", max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        )
    return response


class SessionMixin:
    revoke = False

    def post(self, request, *args, **kwargs):
        if request.data.get("browser_session") is not True:
            return session_response(request, super().post(request, *args, **kwargs))
        check_origin(request)
        value = request.COOKIES.get(COOKIE)
        if not value and not self.revoke:
            raise InvalidToken()
        result = {}
        if value:
            serializer = self.get_serializer(data={"refresh": value})
            try:
                serializer.is_valid(raise_exception=True)
                result = serializer.validated_data
            except TokenError as exc:
                if not self.revoke:
                    raise InvalidToken() from exc
        response = Response(result)
        if self.revoke:
            response.delete_cookie(COOKIE, path=COOKIE_PATH, samesite="Strict")
            response["Cache-Control"] = "no-store"
            return response
        return session_response(request, response)


class RefreshView(SessionMixin, TokenRefreshView):
    pass


class LogoutView(SessionMixin, TokenBlacklistView):
    revoke = True
