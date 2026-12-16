"""
API serialiseerijad.

Avalik API on ainult lugemiseks (filmid, žanrid, kinod, seansid, uudised,
arvustused). Kasutajate, broneeringute ja maksete andmeid siit ei väljastata.
Arvustuse juures on ainult kirjutaja eesnimi ja perekonnanime esitäht.

Faili lõpus on kasutaja konto serialiseerijad (auth_views.py). Oma isikuandmeid
näeb ainult sisselogitud kasutaja ise.
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Cinema, Genre, Hall, Movie, News, Review, Screening, User

USERNAME_TAKEN = "See kasutajanimi on juba kasutusel."
PASSWORD_TOO_SIMILAR = "Parool on liiga sarnane sinu kasutajanime, nime või e-postiga."


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "name"]


class HallSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hall
        fields = ["id", "name", "screen_type", "capacity"]


class CinemaSerializer(serializers.ModelSerializer):
    halls = HallSerializer(many=True, read_only=True)

    class Meta:
        model = Cinema
        fields = ["id", "name", "street_address", "city", "postal_code", "country", "halls"]


class MovieListSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)

    class Meta:
        model = Movie
        fields = [
            "id",
            "title",
            "duration_minutes",
            "release_date",
            "age_rating",
            "language",
            "poster_url",
            "is_featured",
            "genres",
        ]


class MovieDetailSerializer(MovieListSerializer):
    # Arvutab MovieViewSet.get_queryset. null, kui filmil pole ühtegi hinnet.
    average_rating = serializers.FloatField(read_only=True)

    class Meta(MovieListSerializer.Meta):
        fields = MovieListSerializer.Meta.fields + ["description", "trailer_url", "average_rating"]


class ScreeningMovieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Movie
        fields = ["id", "title", "duration_minutes", "age_rating", "poster_url"]


class ScreeningHallSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hall
        fields = ["id", "name", "screen_type"]


class ScreeningCinemaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cinema
        fields = ["id", "name", "city"]


class ScreeningSerializer(serializers.ModelSerializer):
    movie = ScreeningMovieSerializer(read_only=True)
    hall = ScreeningHallSerializer(read_only=True)
    cinema = ScreeningCinemaSerializer(source="hall.cinema", read_only=True)

    class Meta:
        model = Screening
        fields = ["id", "starts_at", "ends_at", "language", "subtitles", "base_price", "movie", "hall", "cinema"]


class NewsSerializer(serializers.ModelSerializer):
    # null = uudis kõigile kinodele
    cinema = ScreeningCinemaSerializer(read_only=True)

    class Meta:
        model = News
        fields = ["id", "title", "body", "image_url", "published_at", "cinema"]


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "created_at", "author"]

    def get_author(self, review):
        # "Artur K." – kogu nime ja e-posti avalikult ei näidata
        initial = f" {review.user.last_name[:1]}." if review.user.last_name else ""
        return f"{review.user.first_name}{initial}"


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Uus arvustus. Kirjutaja on alati sisselogitud kasutaja, seda päringust ei loeta."""

    rating = serializers.IntegerField(
        min_value=1,
        max_value=5,
        # Iga vigase hinde korral sama teade (SRS FR-8.2)
        error_messages=dict.fromkeys(
            ["required", "null", "invalid", "min_value", "max_value", "max_string_length"],
            "Hinnang peab olema vahemikus 1–5.",
        ),
    )

    class Meta:
        model = Review
        fields = ["movie", "rating", "comment"]

    def validate_comment(self, value):
        return value or None  # tühi kommentaar on andmebaasis null

    def validate(self, data):
        if Review.objects.filter(user=self.context["request"].user, movie=data["movie"]).exists():
            raise serializers.ValidationError("Oled seda filmi juba arvustanud.")
        return data


class CurrentUserSerializer(serializers.ModelSerializer):
    """Sisselogitud kasutaja enda andmed. Parooli ega õigusi ei väljastata."""

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone_number", "date_of_birth"]


class ProfileSerializer(serializers.ModelSerializer):
    """Andmed, mida kasutaja saab ise muuta. Kasutajanime muuta ei saa."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone_number", "date_of_birth"]

    def validate_date_of_birth(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("Sünnikuupäev ei saa olla tulevikus.")
        return value


class RegisterSerializer(ProfileSerializer):
    # trim_whitespace=False: tühik parooli alguses või lõpus on parooli osa
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_repeat = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        # is_staff ja is_superuser ei ole nimekirjas, seega ei saa neid registreerudes ise määrata
        fields = [
            "username",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "date_of_birth",
            "password",
            "password_repeat",
        ]
        extra_kwargs = {
            "username": {"validators": [UniqueValidator(User.objects.all(), message=USERNAME_TAKEN)]},
        }

    def validate(self, data):
        password_repeat = data.pop("password_repeat")
        if data["password"] != password_repeat:
            raise serializers.ValidationError({"password_repeat": "Paroolid ei ole ühesugused."})
        try:
            # Reeglid on failis settings.py (AUTH_PASSWORD_VALIDATORS). Kasutajat on vaja,
            # et võrrelda parooli kasutajanime, nime ja e-postiga.
            user = User(**{name: value for name, value in data.items() if name != "password"})
            validate_password(data["password"], user)
        except DjangoValidationError as error:
            # Django enda teade sarnasuse kohta sisaldab ingliskeelset väljanime ("username")
            messages = [PASSWORD_TOO_SIMILAR if e.code == "password_too_similar" else e.messages[0] for e in error.error_list]
            raise serializers.ValidationError({"password": messages})
        return data

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)  # salvestab parooli räsina
        except IntegrityError:
            # Keegi teine võttis sama nime pärast kontrolli, aga enne salvestamist
            raise serializers.ValidationError({"username": [USERNAME_TAKEN]})


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)
