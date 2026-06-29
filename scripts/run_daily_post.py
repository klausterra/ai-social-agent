"""
Orquestrador: pesquisa notícias de IA, gera textos, imagem e dispara webhook N8N.

Uso:
  python run_daily_post.py           # usa horário atual para variar o foco
  python run_daily_post.py --test    # não posta, só imprime payload
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from config import GEMINI_API_KEY, N8N_WEBHOOK_URL, TEXT_MODEL

TZ = timezone(timedelta(hours=-3))

NEWS_FEEDS = [
    "https://news.google.com/rss/search?q=intelig%C3%AAncia+artificial+OR+artificial+intelligence&hl=pt-BR&gl=BR&ceid=BR:pt-419",
    "https://news.google.com/rss/search?q=OpenAI+OR+Google+AI+OR+Anthropic&hl=en-US&gl=US&ceid=US:en",
    "http://export.arxiv.org/rss/cs.AI",
]


def slot_focus(hour: int) -> str:
    if hour < 11:
        return "lançamentos e anúncios frescos da manhã"
    if hour < 16:
        return "pesquisas, papers e avanços técnicos"
    return "análises, impacto no mercado e resumo do dia"


def clean_text(text: str) -> str:
    if not text:
        return ""
    # RSS/Google News às vezes traz &nbsp; literal ou entidade HTML
    text = re.sub(r"(?i)&nbsp;?", " ", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def sanitize_copy(payload: dict[str, str]) -> dict[str, str]:
    return {key: clean_text(value) if isinstance(value, str) else value for key, value in payload.items()}


def fetch_headlines(limit: int = 12) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    seen: set[str] = set()

    for feed_url in NEWS_FEEDS:
        try:
            with urllib.request.urlopen(feed_url, timeout=20) as response:
                root = ET.fromstring(response.read())
        except Exception as exc:
            print(f"Aviso: feed indisponível {feed_url}: {exc}")
            continue

        for item in root.findall(".//item"):
            title = clean_text(item.findtext("title") or "")
            link = (item.findtext("link") or "").strip()
            summary = clean_text(item.findtext("description") or "")
            key = title.lower()
            if not title or key in seen:
                continue
            seen.add(key)
            items.append({"title": title, "url": link, "summary": summary[:400]})
            if len(items) >= limit:
                return items
    return items


def pick_top_story(headlines: list[dict[str, str]], hour: int) -> dict[str, str]:
    if not headlines:
        raise RuntimeError("Nenhuma notícia encontrada nos feeds RSS")
    # Rotação simples por hora para variar entre execuções do mesmo dia
    index = (hour + datetime.now(TZ).day) % len(headlines)
    return headlines[index]


def gemini_generate(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY não configurada em .env")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{TEXT_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8, "maxOutputTokens": 1200},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        data = json.loads(response.read())

    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Resposta inesperada do Gemini: {data}") from exc


def build_copy_template(story: dict[str, str], focus: str) -> dict[str, str]:
    title = clean_text(story["title"])
    summary = clean_text(story["summary"] or title)
    hashtags = "#InteligenciaArtificial #IA #Hipercube #Tech #Inovacao"
    return {
        "news_title": title[:120],
        "news_summary": summary[:280],
        "instagram_text": (
            f"{title}\n\n"
            f"{summary[:500]}\n\n"
            f"📌 Foco de hoje: {focus}\n"
            f"🔗 Saiba mais: {story['url']}\n\n"
            f"{hashtags}"
        ),
        "linkedin_text": (
            f"{title}\n\n"
            f"{summary[:700]}\n\n"
            f"Nesta publicação destacamos {focus} no ecossistema de inteligência artificial.\n\n"
            f"Leia a matéria completa: {story['url']}\n\n"
            f"#InteligenciaArtificial #Hipercube #IA"
        ),
        "image_prompt": (
            f"Premium editorial tech illustration about: {title}. "
            "Futuristic, cinematic lighting, abstract AI motifs, "
            "leave the upper third clean and uncluttered for text overlay, "
            "no text or letters in the image, square 1:1"
        ),
        "source_url": story["url"],
    }


def build_copy(story: dict[str, str], focus: str) -> dict[str, str]:
    prompt = f"""Você é o social media da Hipercube (@hipercubebr), software house de IA.

Notícia escolhida:
Título: {story['title']}
Resumo: {story['summary']}
URL: {story['url']}
Foco desta publicação: {focus}

Gere JSON válido (sem markdown) com:
{{
  "news_title": "título curto em português",
  "news_summary": "2 frases em português",
  "instagram_text": "legenda Instagram em português, tom acessível, 3-5 hashtags relevantes, máx 2200 chars",
  "linkedin_text": "post LinkedIn em português, tom profissional, 2 parágrafos curtos + 3 hashtags, máx 3000 chars",
  "image_prompt": "prompt em inglês para imagem 1:1 futurista sobre a notícia, sem texto ou letras na imagem, terço superior limpo para overlay de texto, estilo editorial tech premium"
}}
"""
    try:
        raw = gemini_generate(prompt)
        raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        payload = json.loads(raw)
        payload["source_url"] = story["url"]
        return payload
    except Exception as exc:
        print(f"Aviso: Gemini texto indisponível ({exc}) — usando template.")
        return build_copy_template(story, focus)


def build_image_subtitle(copy: dict[str, str]) -> str:
    return "@hipercubebr • #InteligenciaArtificial #IA"


def generate_image_url(
    image_prompt: str,
    filename: str,
    *,
    headline: str = "",
    subtitle: str = "",
    test: bool = False,
) -> str:
    script = Path(__file__).resolve().parent / "generate_ai_post.py"
    cmd = [sys.executable, str(script), image_prompt, filename]
    if headline:
        cmd.extend(["--headline", headline])
    if subtitle:
        cmd.extend(["--subtitle", subtitle])
    if test:
        cmd.append("--test")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)

    for line in result.stdout.splitlines():
        if line.startswith("URL="):
            return line.split("=", 1)[1].strip()
        if test and line.startswith("LOCAL="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("generate_ai_post.py não retornou URL= nem LOCAL=")


def post_to_n8n(payload: dict[str, str]) -> dict:
    with httpx.Client(timeout=120.0) as client:
        response = client.post(N8N_WEBHOOK_URL, json=payload)
        response.raise_for_status()
        if response.text.strip():
            return response.json()
    return {"status": response.status_code}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Não dispara webhook N8N")
    args = parser.parse_args()

    now = datetime.now(TZ)
    hour = now.hour
    focus = slot_focus(hour)
    stamp = now.strftime("%Y-%m-%d_%H%M")

    print(f"=== AI Social Post — {now.isoformat()} — foco: {focus} ===")
    headlines = fetch_headlines()
    story = pick_top_story(headlines, hour)
    print(f"Notícia: {story['title']}")

    copy = build_copy(story, focus)
    filename = f"ai_post_{stamp}"
    headline = copy.get("news_title", story["title"])[:120]
    subtitle = build_image_subtitle(copy)
    print("Gerando imagem...")
    image_url = generate_image_url(
        copy["image_prompt"],
        filename,
        headline=headline,
        subtitle=subtitle,
        test=args.test,
    )

    payload = sanitize_copy({
        "instagram_text": copy["instagram_text"],
        "linkedin_text": copy["linkedin_text"],
        "image_url": image_url,
        "news_title": copy.get("news_title", story["title"]),
        "news_summary": copy.get("news_summary", story["summary"][:200]),
        "source_url": story["url"],
    })

    print(json.dumps(payload, ensure_ascii=False, indent=2))

    if args.test:
        print("Modo teste — webhook não enviado.")
        return

    print("Disparando N8N...")
    result = post_to_n8n(payload)
    print("N8N:", result)


if __name__ == "__main__":
    main()
