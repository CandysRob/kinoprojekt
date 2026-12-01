from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.urls import reverse
from django.utils import timezone

from .models import Cinema, News, Review, User
from .test_api import ApiTestData


class NewsReviewData(ApiTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        now = timezone.now()
        cls.other_cinema = Cinema.objects.create(
            name="Kino Laine", street_address="Jõe 5", city="Tartu", postal_code="50101", country="Eesti"
        )
        cls.old_news = News.objects.create(title="Vana uudis", body="...", published_at=now - timedelta(days=5))
        cls.new_news = News.objects.create(title="Uus uudis", body="...", cinema=cls.cinema, published_at=now - timedelta(hours=1))
        cls.other_news = News.objects.create(title="Tartu uudis", body="...", cinema=cls.other_cinema, published_at=now - timedelta(days=1))
        cls.draft = News.objects.create(title="Mustand", body="...", published_at=None)
        cls.scheduled = News.objects.create(title="Homme", body="...", published_at=now + timedelta(days=1))

        cls.user = User.objects.create_user("mari", "mari@example.com", "parool123", first_name="Mari", last_name="Tamm", phone_number="+372 5555 5555")
        cls.old_review = Review.objects.create(user=cls.user, movie=cls.movie, rating=4, comment="Hea")
        Review.objects.filter(pk=cls.old_review.pk).update(created_at=now - timedelta(days=2))
        cls.new_review = Review.objects.create(user=cls.user, movie=cls.movie, rating=5, comment="Väga hea")
        cls.other_review = Review.objects.create(user=cls.user, movie=cls.other_movie, rating=2)

    def setUp(self):
        cache.clear()


class NewsApiTests(NewsReviewData):
    def test_only_published_news_newest_first(self):
        titles = [n["title"] for n in self.client.get(reverse("news-list")).json()]
        self.assertEqual(titles, ["Uus uudis", "Tartu uudis", "Vana uudis"])

    def test_cinema_filter_includes_news_for_all_cinemas(self):
        data = self.client.get(reverse("news-list"), {"cinema": self.cinema.id}).json()
        self.assertEqual([n["title"] for n in data], ["Uus uudis", "Vana uudis"])
        self.assertEqual(data[0]["cinema"]["name"], "Kino Täht")
        self.assertIsNone(data[1]["cinema"])

    def test_draft_is_not_shown_by_id(self):
        self.assertEqual(self.client.get(reverse("news-detail", args=[self.draft.id])).status_code, 404)

    def test_invalid_cinema_filter_returns_400(self):
        self.assertEqual(self.client.get(reverse("news-list"), {"cinema": "abc"}).status_code, 400)

    def test_second_request_comes_from_cache(self):
        first = self.client.get(reverse("news-list")).json()
        with self.assertNumQueries(0):
            self.assertEqual(self.client.get(reverse("news-list")).json(), first)

    def test_publishing_news_clears_cache(self):
        self.client.get(reverse("news-list"))
        self.draft.published_at = timezone.now()
        self.draft.save()
        self.assertEqual(self.client.get(reverse("news-list")).json()[0]["title"], "Mustand")


class ReviewApiTests(NewsReviewData):
    def test_movie_reviews_newest_first_with_short_author_name(self):
        data = self.client.get(reverse("review-list"), {"movie": self.movie.id}).json()
        self.assertEqual([r["id"] for r in data], [self.new_review.id, self.old_review.id])
        self.assertEqual(data[0]["author"], "Mari T.")
        self.assertNotIn("email", data[0])

    def test_movie_is_required(self):
        self.assertEqual(self.client.get(reverse("review-list")).status_code, 400)

    def test_new_review_clears_only_that_movies_cache(self):
        self.client.get(reverse("review-list"), {"movie": self.movie.id})
        self.client.get(reverse("review-list"), {"movie": self.other_movie.id})
        Review.objects.create(user=self.user, movie=self.movie, rating=3, comment="Uus")
        self.assertIsNone(cache.get(f"api:review:list:{self.movie.id}"))
        self.assertIsNotNone(cache.get(f"api:review:list:{self.other_movie.id}"))
        comments = [r["comment"] for r in self.client.get(reverse("review-list"), {"movie": self.movie.id}).json()]
        self.assertEqual(comments[0], "Uus")


class NewIndexTests(NewsReviewData):
    def explain(self, sql, params):
        # Väikeses testitabelis eelistaks PostgreSQL täielikku läbivaatust, seega keelame selle
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL enable_seqscan = off")
            cursor.execute("EXPLAIN " + sql, params)
            return "\n".join(row[0] for row in cursor.fetchall())

    def test_news_list_uses_published_at_index(self):
        queryset = News.objects.filter(published_at__lte=timezone.now()).order_by("-published_at")[:20]
        sql, params = queryset.query.sql_with_params()
        self.assertIn("news_published_at_idx", self.explain(sql, params))

    def test_movie_reviews_use_movie_created_index(self):
        queryset = Review.objects.filter(movie_id=self.movie.id).order_by("-created_at")[:50]
        sql, params = queryset.query.sql_with_params()
        self.assertIn("review_movie_created_idx", self.explain(sql, params))
