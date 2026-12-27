from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.common.management.commands.seed import (
    ARTICLES,
    ARTICLE_IMAGE_MANIFEST,
    ARTICLE_SLUGS,
    Command,
    article_image_path,
)
from apps.common.management.commands.qma_error_articles import QMA_ERROR_ARTICLES
from apps.common.management.commands.danfoss_error_articles import DANFOSS_ERROR_ARTICLES
from apps.common.management.commands.abb_error_articles import ABB_ERROR_ARTICLES


class ArticleImageSeedingTests(SimpleTestCase):
    def test_seeded_articles_use_topic_queries_instead_of_a_shared_photo(self):
        self.assertTrue(ARTICLE_SLUGS)
        for article in ARTICLES:
            with self.subTest(slug=article["slug"]):
                self.assertTrue(article.get("image_query"))
                self.assertNotIn("image_url", article)

    def test_every_seeded_article_has_a_local_photo(self):
        self.assertSetEqual(set(ARTICLE_IMAGE_MANIFEST), ARTICLE_SLUGS)
        image_paths = [article_image_path(article) for article in ARTICLES]
        source_ids = [ARTICLE_IMAGE_MANIFEST[article["slug"]]["source_id"] for article in ARTICLES]
        self.assertEqual(len(image_paths), len(ARTICLE_SLUGS))
        # Danfoss and ABB guides still share one brand product cover per family;
        # each QMA guide now has its own fault-specific technical cover.
        shared_families = (DANFOSS_ERROR_ARTICLES, ABB_ERROR_ARTICLES)
        expected_unique_images = len(ARTICLE_SLUGS) - sum(len(family) - 1 for family in shared_families)
        self.assertEqual(len(set(image_paths)), expected_unique_images)
        qma_paths = [article_image_path(a) for a in ARTICLES if a["slug"].startswith("qma-drive-")]
        self.assertEqual(len(set(qma_paths)), len(QMA_ERROR_ARTICLES))
        self.assertEqual(len(set(source_ids)), expected_unique_images)

        for image_path in image_paths:
            with self.subTest(image_path=image_path):
                self.assertTrue(
                    (Path(__file__).resolve().parents[2] / "frontend" / "public" / image_path.lstrip("/")).is_file()
                )

    def test_article_search_results_are_unique_and_never_borrowed_from_fallback(self):
        command = Command()
        records = [
            {"slug": ARTICLES[0]["slug"], "image_query": "solar guide"},
            {"slug": ARTICLES[1]["slug"], "image_query": "drive guide"},
            {"slug": ARTICLES[2]["slug"], "image_query": "empty guide"},
        ]
        shared = {"url": "https://images.example/shared.jpg"}
        solar = {"url": "https://images.example/solar.jpg"}
        drive = {"url": "https://images.example/drive.jpg"}
        fallback = {"url": "https://images.example/generic.jpg"}

        def search(query):
            return {
                "solar guide": [shared, solar],
                "drive guide": [shared, drive],
                "empty guide": [],
                "industrial inverter repair technician": [fallback],
            }.get(query, [])

        with patch.object(command, "search", side_effect=search):
            images = command.find_images(records, "slug", refresh=False)

        self.assertEqual(images[ARTICLES[0]["slug"]]["url"], shared["url"])
        self.assertEqual(images[ARTICLES[1]["slug"]]["url"], drive["url"])
        self.assertNotIn(ARTICLES[2]["slug"], images)
        self.assertEqual(len({image["url"] for image in images.values()}), len(images))
