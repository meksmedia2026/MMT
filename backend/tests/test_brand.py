"""One logo feeds every page and document. Run from backend/: python -m unittest discover tests"""
import io
import os
import unittest
from unittest import mock

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1")
os.environ.setdefault("SECRET_KEY", "test-only-" + "x" * 40)

from PIL import Image  # noqa: E402

from app.services import brand  # noqa: E402

COMPANY = {"name": "Meks Media Tech", "tagline": "Solar"}


def picture(size=(600, 150), colour=(200, 20, 20, 255), clear_edge=30) -> bytes:
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    image.paste(colour, (0, 0, size[0] // 3, size[1]))
    image.paste(colour, (size[0] // 2 + clear_edge, 0, size[0], size[1]))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def opened(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data)).convert("RGBA")


class BrandTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder = self.enterContext(__import__("tempfile").TemporaryDirectory())
        self.file = brand.STATIC_DIR.__class__(self.folder) / "logo.png"
        self.file.write_bytes(brand.TEMPORARY_LOGO.read_bytes())
        self.enterContext(mock.patch.object(brand, "LOGO_FILE", self.file))
        self.enterContext(mock.patch.object(brand, "_active", None))
        self.enterContext(mock.patch.object(brand, "_source", ()))

    async def test_replacing_the_file_changes_every_picture(self):
        before = await brand.refresh(COMPANY)
        self.assertTrue(before.temporary)
        names = [brand.LOGO, brand.LOGO_ON_DARK, brand.SHARE, "favicon.ico", *(f"icon-{s}.png" for s in brand.ICON_SIZES)]
        old = {n: before.file(n) for n in names}
        self.file.write_bytes(picture())
        after = await brand.refresh(COMPANY)
        self.assertFalse(after.temporary)
        self.assertNotEqual(before.version, after.version)
        for name in names:
            self.assertNotEqual(old[name], after.file(name), name)

    async def test_an_uploaded_logo_wins_over_the_file(self):
        with mock.patch.object(brand, "_fetch", mock.AsyncMock(return_value=picture())):
            current = await brand.refresh({**COMPANY, "logo_url": "https://example.com/logo.png"})
        self.assertFalse(current.temporary)
        self.assertTrue(current.wide)

    async def test_a_broken_logo_shows_the_temporary_one(self):
        self.file.write_bytes(b"not a picture")
        self.assertTrue((await brand.refresh(COMPANY)).temporary)
        self.file.unlink()
        self.assertTrue((await brand.refresh(COMPANY)).temporary)

    async def test_dark_and_white_logos_stay_visible(self):
        self.file.write_bytes(picture(colour=(0, 0, 0, 255)))
        dark = await brand.refresh(COMPANY)
        self.assertEqual(opened(dark.file(brand.LOGO_ON_DARK)).getpixel((80, 4))[:3], (255, 255, 255))
        self.assertIs(dark.on_light, dark.logo)
        self.file.write_bytes(picture(colour=(255, 255, 255, 255)))
        white = await brand.refresh(COMPANY)
        self.assertEqual(opened(white.file(brand.LOGO)).getpixel((80, 4))[:3], (0, 0, 0))
        self.assertIs(white.on_dark, white.logo)

    async def test_a_square_icon_is_used_for_tabs_only(self):
        with mock.patch.object(brand, "_fetch", mock.AsyncMock(return_value=picture((200, 200), (0, 90, 200, 255), -100))):
            current = await brand.refresh({**COMPANY, "icon_url": "https://example.com/icon.png"})
        self.assertEqual(opened(current.file("icon-192.png")).getpixel((96, 96))[:3], (0, 90, 200))
        self.assertNotEqual(opened(current.file(brand.LOGO)).getpixel((5, 200))[:3], (0, 90, 200))


if __name__ == "__main__":
    unittest.main()
