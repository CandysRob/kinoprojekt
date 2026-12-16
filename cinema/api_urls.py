from django.urls import path
from rest_framework.routers import DefaultRouter, SimpleRouter

from . import api_views, auth_views, booking_views

router = DefaultRouter()
router.register("movies", api_views.MovieViewSet, basename="movie")
router.register("genres", api_views.GenreViewSet, basename="genre")
router.register("cinemas", api_views.CinemaViewSet, basename="cinema")
router.register("screenings", api_views.ScreeningViewSet, basename="screening")
router.register("news", api_views.NewsViewSet, basename="news")
router.register("reviews", api_views.ReviewViewSet, basename="review")

# Eraldi ruuter, sest /api/ loetleb ainult avalikke andmeid (SRS FR-11.1)
private_router = SimpleRouter()
private_router.register("bookings", booking_views.BookingViewSet, basename="booking")

urlpatterns = router.urls + private_router.urls + [
    path("auth/me/", auth_views.MeView.as_view(), name="auth-me"),
    path("auth/register/", auth_views.RegisterView.as_view(), name="auth-register"),
    path("auth/login/", auth_views.LoginView.as_view(), name="auth-login"),
    path("auth/logout/", auth_views.LogoutView.as_view(), name="auth-logout"),
]
