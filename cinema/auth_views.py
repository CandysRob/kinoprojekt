"""
Kasutaja konto API: registreerumine, sisselogimine, väljalogimine ja oma andmed.

    GET   /api/auth/me/        -> {"user": {...}} või {"user": null}, kui pole sisse logitud
    PATCH /api/auth/me/        -> muudab enda andmeid
    POST  /api/auth/register/  -> loob konto ja logib kohe sisse
    POST  /api/auth/login/     -> logib sisse
    POST  /api/auth/logout/    -> logib välja

Sisselogimist hoiab Django seanss (küpsis `sessionid`). Muutev päring vajab ka
CSRF-märki: brauser saab selle küpsisest `csrftoken` ja saadab tagasi päises
`X-CSRFToken` (frontend/src/api.js). Küpsise annab GET /api/auth/me/.

Need vaated ei ole ruuteris, sest need ei ole andmete nimekirjad ja /api/
loetleb ainult avalikke andmeid.
"""

from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .api_views import review_cache_key
from .serializers import CurrentUserSerializer, LoginSerializer, ProfileSerializer, RegisterSerializer


# DRF kontrollib CSRF-märki ainult sisselogitud kasutajal. csrf_protect nõuab seda
# kõigilt, sest ka registreerumine ja sisselogimine muudavad seanssi.
@method_decorator([never_cache, csrf_protect], name="dispatch")
class AuthView(APIView):
    permission_classes = [AllowAny]

    def user_response(self, user, status_code=status.HTTP_200_OK):
        data = CurrentUserSerializer(user).data if user.is_authenticated else None
        return Response({"user": data}, status=status_code)


class MeView(AuthView):
    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return self.user_response(request.user)

    def patch(self, request):
        if not request.user.is_authenticated:
            raise NotAuthenticated()
        # partial=True: saata võib ka ainult muudetud väljad
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Arvustuste juures on kirjutaja nimi, seega ei tohi vana nimi vahemällu jääda
        cache.delete_many([review_cache_key(movie_id) for movie_id in user.reviews.values_list("movie_id", flat=True)])
        return self.user_response(user)


class RegisterView(AuthView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        login(request, user)
        return self.user_response(user, status.HTTP_201_CREATED)


class LoginView(AuthView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # authenticate() annab None ka siis, kui konto on mitteaktiivne (is_active=False)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            # Üks teade kõigil juhtudel: ei ütle, kas selline kasutajanimi on olemas
            raise ValidationError({"non_field_errors": ["Vale kasutajanimi või parool."]})
        login(request, user)
        return self.user_response(user)


class LogoutView(AuthView):
    def post(self, request):
        logout(request)
        return self.user_response(request.user)
