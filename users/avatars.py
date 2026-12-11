from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont


class TimberWolfAvatarGenerator:
    """Создаёт PNG с первой буквой имени."""

    size = 160
    font_candidates = (
        "DejaVuSans.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        settings.BASE_DIR / "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf",
    )

    @classmethod
    def generate(cls, name):
        initial = (name.strip()[:1] or "?").upper()
        image = Image.new("RGB", (cls.size, cls.size), "#dfece7")
        draw = ImageDraw.Draw(image)
        font = cls.get_font()
        left, top, right, bottom = draw.textbbox((0, 0), initial, font=font)
        x = (cls.size - right - left) / 2
        y = (cls.size - bottom - top) / 2
        draw.text((x, y), initial, font=font, fill="#243b32")

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=f"avatar_{uuid4().hex}.png")

    @classmethod
    def get_font(cls):
        for candidate in cls.font_candidates:
            try:
                return ImageFont.truetype(str(candidate), size=80)
            except OSError:
                continue
        return ImageFont.load_default(size=80)
