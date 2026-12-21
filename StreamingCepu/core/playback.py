import re
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.views.static import serve
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import Film


def public_image(request, path):
    root = Path(settings.MEDIA_ROOT).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or target.suffix.lower() not in {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif",
    }:
        raise Http404
    relative = target.relative_to(root)
    if relative.parent != Path("films") and relative.parts[0] != "avatars":
        raise Http404
    return serve(request, str(relative), document_root=root)


def byte_interval(header, size):
    if not header:
        return 0, size
    match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", header)
    if not match or not any(match.groups()):
        raise ValueError
    first, last = match.groups()
    if not first:
        start, stop = max(size - int(last), 0), size
    else:
        start = int(first)
        stop = min(size, int(last) + 1) if last else size
    if start >= stop:
        raise ValueError
    return start, stop


def chunks(path, start, stop):
    with path.open("rb") as source:
        source.seek(start)
        remaining = stop - start
        while remaining:
            block = source.read(min(remaining, 1024 * 1024))
            if not block:
                break
            remaining -= len(block)
            yield block


@api_view(["GET", "HEAD"])
@authentication_classes([JWTAuthentication])
@permission_classes([AllowAny])
def stream_video(request, video_id):
    origin = settings.FRONTEND_ORIGIN
    ref = request.headers.get("Referer", "")
    if ref != origin and not ref.startswith(origin + "/"):
        return JsonResponse({"error": "Доступ запрещён"}, status=403)

    # A browser video element cannot attach an Authorization header.
    # HEAD issues a narrowly scoped, signed playback cookie for this film.
    salt = f"playback:{video_id}"
    lifetime = 4 * 3600
    mark = f"u{request.user.pk}" if request.user.is_authenticated else "fu"
    if request.method == "GET" and not request.user.is_authenticated:
        mark = request.get_signed_cookie("playback", default=None, salt=salt, max_age=lifetime)
        if not mark:
            return JsonResponse({"error": "Откройте фильм заново."}, status=403)

    film = get_object_or_404(Film.objects.only("id", "video"), id=video_id)
    root = (Path(settings.MEDIA_ROOT) / "films/videos").resolve()
    path = Path(film.video.path).resolve() if film.video else None
    if path and not path.is_relative_to(root):
        raise Http404
    if settings.DEBUG and settings.LOCAL_DEMO and (not path or not path.is_file()):
        path = (root / "streamkipu-demo.mp4").resolve()
    if path is None:
        raise Http404
    if not path.is_relative_to(root) or not path.is_file():
        return JsonResponse({"error": "Видеофайл не найден"}, status=404)
    size = path.stat().st_size
    header = request.headers.get("Range") if request.method == "GET" else None
    try:
        start, stop = byte_interval(header, size)
    except ValueError:
        return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})

    if request.method == "HEAD":
        response = HttpResponse(content_type="video/mp4")
        response.set_signed_cookie("playback", mark, salt=salt, max_age=lifetime,
                                   path=request.path, httponly=True, secure=request.is_secure(),
                                   samesite="Strict")
    else:
        response = StreamingHttpResponse(chunks(path, start, stop), status=206 if header else 200,
                                         content_type="video/mp4")
        if header:
            response["Content-Range"] = f"bytes {start}-{stop - 1}/{size}"
    response["Content-Length"] = str(stop - start)
    response["Accept-Ranges"] = "bytes"
    response["X-Watermark-Text"] = mark
    response["Cache-Control"] = "private, no-store"
    return response
