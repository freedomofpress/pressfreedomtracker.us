from django.test import TestCase

from wagtail.models import Site
from wagtail.rich_text import RichText

from common.tests.factories import CategoryPageFactory, CustomImageFactory
from incident.api.serializers import CategorySerializer, ExportIncidentSerializer
from incident.models import IncidentPage
from incident.tests.factories import IncidentPageWithBodyFactory


class CategorySerializerTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        site = Site.objects.get(is_default_site=True)
        cls.category = CategoryPageFactory(parent=site.root_page)

    def test_successfully_serializes_category_page_urls(self):
        result = CategorySerializer(self.category)
        self.assertEqual(self.category.get_full_url(), result.data["url"])

    def test_resolves_methodology_links_in_html(self):
        category_with_link = CategoryPageFactory(
            parent=self.category.get_parent(),
            methodology=f"""Click <a id="{self.category.pk}" linktype="page">here</a>.""",
        )
        result = CategorySerializer(category_with_link)
        self.assertIn(
            self.category.url,
            result.data["methodology"],
        )


class IncidentListSerializerTestCase(TestCase):
    def test_converts_bodies_in_bulk(self):
        # Shared image for incidents, so the bulk lookup sees it repeated
        shared_image = CustomImageFactory()
        for _ in range(3):
            IncidentPageWithBodyFactory(
                body__0__rich_text=RichText("<p>Text</p>"),
                body__1__image=shared_image,
                body__2__aligned_image__caption=RichText("Caption"),
                body__3__image__image__title="Own image",
            )

        expected = {
            incident.title: str(incident.body)
            for incident in IncidentPage.objects.all()
        }

        # Create one incident and serialize it, it should be 2 queries, one for
        # the incidents and one for the shared image
        incidents = list(IncidentPage.objects.all())
        serializer = ExportIncidentSerializer(
            incidents, many=True, context={"requested_fields": {"title", "body"}}
        )
        with self.assertNumQueries(2):
            rows = serializer.data

        self.assertEqual({row["title"]: row["body"] for row in rows}, expected)
        for body in expected.values():
            self.assertEqual(body.count("<img"), 3)
