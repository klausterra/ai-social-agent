"""
Gera imagem com Gemini Imagen 4, adiciona texto + logo Hipercube e publica em imagens.hipercube.ia.br.

Uso:
  python generate_ai_post.py "<prompt>" "<filename_sem_ext>" [--headline "título"] [--subtitle "linha"] [--test]
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

import paramiko
from PIL import Image, ImageDraw, ImageFont

from config import (
    GEMINI_API_KEY,
    IMAGE_MODEL,
    LOGO_PATH,
    OUTPUT_DIR,
    PUBLIC_IMAGE_BASE,
    REMOTE_IMAGE_DIR,
    SSH_KEY,
    SSH_LXC_ID,
    SSH_XEON_HOST,
)

FONT_CANDIDATES_BOLD = (
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\Arial Bold.ttf",
    "arialbd.ttf",
    "DejaVuSans-Bold.ttf",
)
FONT_CANDIDATES_REGULAR = (
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\Arial.ttf",
    "arial.ttf",
    "DejaVuSans.ttf",
)


def _load_font(candidates: tuple[str, ...], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for font_name in candidates:
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_text(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = words[0]
    draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

    for word in words[1:]:
        trial = f"{current} {word}"
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines[:3]


def _draw_text_with_shadow(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
    shadow_offset: int = 2,
) -> None:
    x, y = xy
    shadow = (0, 0, 0, 180)
    for dx, dy in ((shadow_offset, shadow_offset), (shadow_offset, 0), (0, shadow_offset)):
        draw.text((x + dx, y + dy), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def make_placeholder_image(width: int = 1024, height: int = 1024) -> bytes:
    """Gradiente simples para modo --test sem chamar a API Imagen."""
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        ratio = y / max(height - 1, 1)
        color = (
            int(18 + ratio * 35),
            int(28 + ratio * 50),
            int(72 + ratio * 90),
        )
        draw.line([(0, y), (width, y)], fill=color)
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=92)
    return out.getvalue()


def generate_image(prompt: str) -> bytes:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY não configurada em .env")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{IMAGE_MODEL}:predict?key={GEMINI_API_KEY}"
    )
    body = json.dumps(
        {
            "instances": [{"prompt": prompt}],
            "parameters": {
                "sampleCount": 1,
                "aspectRatio": "1:1",
                "outputMimeType": "image/jpeg",
            },
        }
    ).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = json.loads(response.read())
    return base64.b64decode(data["predictions"][0]["bytesBase64Encoded"])


def add_text_overlay(
    img_bytes: bytes,
    headline: str,
    subtitle: str = "",
) -> bytes:
    if not headline.strip() and not subtitle.strip():
        return img_bytes

    img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    width, height = img.size
    pad_x = int(width * 0.06)
    max_text_w = width - 2 * pad_x

    headline_font = _load_font(FONT_CANDIDATES_BOLD, int(height * 0.052))
    subtitle_font = _load_font(FONT_CANDIDATES_REGULAR, int(height * 0.032))

    headline_lines = _wrap_text(headline.strip(), headline_font, max_text_w) if headline.strip() else []
    subtitle_line = subtitle.strip()[:90] if subtitle.strip() else ""

    draw_probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    line_gap = int(height * 0.012)
    headline_h = 0
    for line in headline_lines:
        bbox = draw_probe.textbbox((0, 0), line, font=headline_font)
        headline_h += bbox[3] - bbox[1] + line_gap
    subtitle_h = 0
    if subtitle_line:
        bbox = draw_probe.textbbox((0, 0), subtitle_line, font=subtitle_font)
        subtitle_h = bbox[3] - bbox[1] + int(height * 0.018)

    content_h = headline_h + subtitle_h + int(height * 0.04)
    bar_h = min(int(height * 0.34), max(int(height * 0.18), content_h))
    overlay = Image.new("RGBA", (width, bar_h), (0, 0, 0, 0))
    bar_draw = ImageDraw.Draw(overlay)
    bar_draw.rectangle((0, 0, width, bar_h), fill=(0, 0, 0, 175))

    y = int(bar_h * 0.12)
    for line in headline_lines:
        _draw_text_with_shadow(
            bar_draw,
            (pad_x, y),
            line,
            headline_font,
            fill=(255, 255, 255, 255),
        )
        bbox = bar_draw.textbbox((pad_x, y), line, font=headline_font)
        y += bbox[3] - bbox[1] + line_gap

    if subtitle_line:
        _draw_text_with_shadow(
            bar_draw,
            (pad_x, y),
            subtitle_line,
            subtitle_font,
            fill=(210, 220, 235, 255),
            shadow_offset=1,
        )

    img.paste(overlay, (0, 0), overlay)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="JPEG", quality=92)
    return out.getvalue()


def add_logo_overlay(img_bytes: bytes, logo_path: str, website: str = "hipercube.ia.br") -> bytes:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    width, height = img.size
    bar_h = int(height * 0.14)
    overlay = Image.new("RGBA", (width, bar_h), (0, 0, 0, 200))

    if Path(logo_path).exists():
        logo = Image.open(logo_path).convert("RGBA")
        logo_h = int(bar_h * 0.85)
        ratio = logo_h / logo.height
        logo_w = int(logo.width * ratio)
        logo = logo.resize((logo_w, logo_h), Image.LANCZOS)
        pad = int(bar_h * 0.07)
        overlay.paste(logo, (pad, pad), logo)

    draw = ImageDraw.Draw(overlay)
    font_size = int(bar_h * 0.32)
    font = _load_font(FONT_CANDIDATES_REGULAR, font_size)

    bbox = draw.textbbox((0, 0), website, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = width - text_w - int(bar_h * 0.1)
    text_y = (bar_h - text_h) // 2
    draw.text((text_x, text_y), website, font=font, fill=(220, 220, 220, 255))
    img.paste(overlay, (0, height - bar_h), overlay)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="JPEG", quality=92)
    return out.getvalue()


def add_social_overlays(
    img_bytes: bytes,
    logo_path: str,
    headline: str = "",
    subtitle: str = "",
    website: str = "hipercube.ia.br",
) -> bytes:
    if headline.strip() or subtitle.strip():
        img_bytes = add_text_overlay(img_bytes, headline=headline, subtitle=subtitle)
    return add_logo_overlay(img_bytes, logo_path, website=website)


def upload_to_server(local_path: str, filename: str) -> str:
    xeon = paramiko.SSHClient()
    xeon.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    xeon.connect(
        hostname=SSH_XEON_HOST,
        port=22,
        username="root",
        key_filename=SSH_KEY,
        timeout=15,
        look_for_keys=False,
        allow_agent=False,
    )
    remote_tmp = f"/tmp/{filename}"
    sftp = xeon.open_sftp()
    sftp.put(local_path, remote_tmp)
    sftp.close()
    _, stdout, _ = xeon.exec_command(
        f"pct push {SSH_LXC_ID} {remote_tmp} {REMOTE_IMAGE_DIR}/{filename} && rm {remote_tmp}",
        timeout=30,
    )
    stdout.read()
    xeon.close()
    return f"{PUBLIC_IMAGE_BASE}/{filename}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera imagem social com overlay de texto e logo.")
    parser.add_argument("prompt", help="Prompt para Imagen (sem texto na imagem gerada)")
    parser.add_argument("filename", help="Nome do arquivo (com ou sem .jpg)")
    parser.add_argument("--headline", default="", help="Manchete exibida no topo da imagem")
    parser.add_argument("--subtitle", default="", help="Linha secundária (ex.: @hipercubebr)")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Usa imagem placeholder local; não chama Imagen nem faz upload",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    filename = args.filename
    if not filename.endswith(".jpg"):
        filename += ".jpg"

    out_path = Path(OUTPUT_DIR) / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.test:
        print("[1/3] Modo teste — imagem placeholder (sem Imagen)...")
        img_bytes = make_placeholder_image()
    else:
        print("[1/4] Gerando imagem com Imagen 4...")
        img_bytes = generate_image(args.prompt)

    step_overlay = "[2/3]" if args.test else "[2/4]"
    print(f"{step_overlay} Adicionando texto e logo Hipercube...")
    img_bytes = add_social_overlays(
        img_bytes,
        LOGO_PATH,
        headline=args.headline,
        subtitle=args.subtitle,
    )

    step_save = "[3/3]" if args.test else "[3/4]"
    print(f"{step_save} Salvando em {out_path}...")
    out_path.write_bytes(img_bytes)

    if args.test:
        print(f"LOCAL={out_path}")
        return

    print("[4/4] Enviando para servidor...")
    public_url = upload_to_server(str(out_path), filename)
    print(f"URL={public_url}")


if __name__ == "__main__":
    main()
