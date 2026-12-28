from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.test import TestCase

import wagtail_factories

from common.blocks import AlignedCaptionedImageBlock, InlinePDFBlock


class AlignedCaptionedImageBlockGetContextTest(TestCase):
    def test_get_context_with_content_warning_unwraps_first_item(self):
        warning_text = "This image may be disturbing."
        block = AlignedCaptionedImageBlock()
        value = block.to_python(
            {
                "content_warning": [warning_text],
            }
        )
        block.get_context(value)
        self.assertEqual(value["content_warning"], warning_text)

    def test_get_context_without_content_warning_leaves_value_unchanged(self):
        block = AlignedCaptionedImageBlock()
        value = block.to_python(
            {
                "content_warning": [],
            }
        )

        block.get_context(value)
        self.assertEqual(list(value["content_warning"]), [])


class InlinePDFBlockTest(TestCase):
    def setUp(self):
        self.block = InlinePDFBlock()

    def create_document(self, filename):
        return wagtail_factories.DocumentFactory(
            title="Court filing",
            file__from_file=ContentFile(b"%PDF-1.4", name=filename),
        )

    def test_clean_accepts_pdf(self):
        for filename in ("filing.pdf", "filing.PDF"):
            with self.subTest(filename=filename):
                document = self.create_document(filename)
                cleaned_value = self.block.clean(
                    self.block.to_python({"document": document.pk})
                )
                self.assertEqual(cleaned_value["document"], document)

    def test_clean_rejects_non_pdf(self):
        for filename in ("filing.docx", "filing.pdf.txt", "filing"):
            with self.subTest(filename=filename):
                document = self.create_document(filename)
                with self.assertRaises(ValidationError) as cm:
                    self.block.clean(self.block.to_python({"document": document.pk}))
                self.assertEqual(
                    cm.exception.block_errors,
                    {"document": ValidationError("Please choose a PDF document.")},
                )

    def test_clean_requires_document(self):
        with self.assertRaises(ValidationError) as cm:
            self.block.clean(self.block.to_python({"document": None}))
        self.assertEqual(
            cm.exception.block_errors["document"].messages,
            ["This field is required."],
        )

    def test_render_embeds_document_in_viewer(self):
        document = self.create_document("filing.pdf")
        html = self.block.render(self.block.to_python({"document": document.pk}))

        self.assertIn(f"pdf.js/web/viewer.html?file={document.url}", html)
        self.assertIn('title="Court filing (PDF)"', html)

    def test_render_is_empty_when_document_was_deleted(self):
        document = self.create_document("filing.pdf")
        raw_value = {"document": document.pk}
        document.delete()

        html = self.block.render(self.block.to_python(raw_value))
        self.assertEqual(html.strip(), "")
