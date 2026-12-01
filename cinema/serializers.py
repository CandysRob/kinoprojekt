"""
API serialiseerijad.

API on ainult lugemiseks ja näitab avalikke andmeid (filmid, žanrid, kinod,
seansid, uudised, arvustused). Kasutajate, broneeringute ja maksete andmeid
siit ei väljastata. Arvustuse juures on ainult kirjutaja eesnimi ja
perekonnanime esitäht.
"""

from rest_framework import serializers

from .models import Cinema, Genre, Hall, Movie, News, Review, Screening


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
    class Meta(MovieListSerializer.Meta):
        fields = MovieListSerializer.Meta.fields + ["description", "trailer_url"]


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
