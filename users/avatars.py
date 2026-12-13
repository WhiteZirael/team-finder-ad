from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

DEFAULT_AVATAR_SIZE = 160
AVATAR_FONT_SIZE = 80
AVATAR_INITIAL_LENGTH = 1
AVATAR_BACKGROUND_COLOR = "#dfece7"
AVATAR_TEXT_COLOR = "#243b32"
TEXT_ORIGIN = (0, 0)


class TimberWolfAvatarGenerator:
    """Создаёт PNG с первой буквой имени."""

    size = DEFAULT_AVATAR_SIZE
    font_candidates = (
        "DejaVuSans.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        settings.BASE_DIR / "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf",
    )

    @classmethod
    def generate(cls, name):
        initial = (name.strip()[:AVATAR_INITIAL_LENGTH] or "?").upper()
        image = Image.new("RGB", (cls.size, cls.size), AVATAR_BACKGROUND_COLOR)
        draw = ImageDraw.Draw(image)
        font = cls.get_font()
        left, top, right, bottom = draw.textbbox(TEXT_ORIGIN, initial, font=font)
        x = (cls.size - right - left) / 2
        y = (cls.size - bottom - top) / 2
        draw.text((x, y), initial, font=font, fill=AVATAR_TEXT_COLOR)

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=f"avatar_{uuid4().hex}.png")

    @classmethod
    def get_font(cls):
        for candidate in cls.font_candidates:
            try:
                return ImageFont.truetype(str(candidate), size=AVATAR_FONT_SIZE)
            except OSError:
                continue
        return ImageFont.load_default(size=AVATAR_FONT_SIZE)
