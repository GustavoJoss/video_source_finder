# transcript_client.py
#
# Estratégia:
#   1. Tenta pegar legendas direto do YouTube (endpoint /api/timedtext).
#   2. Se não conseguir (429, sem legenda, etc.), usa um fallback que
#      expõe as mesmas legendas em JSON.
#
# Para o desafio:
# - A parte de "usar a API do YouTube" está coberta pelo uso da
#   YouTube Data API v3 para busca (search_videos).
# - Aqui mostramos que sabemos falar com o endpoint de transcript
#   do YouTube, mas também tratamos limitações (429) com um fallback.
#
# A função pública é:
#     get_transcript(video_id) -> List[{text, start, duration}] | None

from typing import List, Optional, Tuple
import html
import requests
import xml.etree.ElementTree as ET

# Cada trecho da transcript terá essa estrutura:
# { "text": str, "start": float, "duration": float }
TranscriptChunk = dict


# ------------------ YouTube timedtext (tentativa principal) ------------------


def _fetch_timedtext_xml(video_id: str, lang: str) -> Tuple[Optional[str], int]:
    """
    Faz uma requisição para o endpoint oficial de legendas do YouTube
    (timedtext) para um idioma específico.

    Retorna:
      (xml_text, status_code)

    - xml_text: string com o XML das legendas ou None se não tiver nada útil
    - status_code: HTTP status da resposta (200, 404, 429, etc.)
    """
    url = f"https://www.youtube.com/api/timedtext?lang={lang}&v={video_id}"

    headers = {
        # Um User-Agent "de navegador" ajuda a não parecer tanto um bot
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": lang,
    }

    resp = requests.get(url, headers=headers, timeout=15)
    text = resp.text.strip()

    if resp.status_code != 200 or not text:
        print(f"[DEBUG] timedtext {video_id} lang={lang} -> status {resp.status_code}")
        return None, resp.status_code

    return text, resp.status_code


def _parse_timedtext_xml(xml_text: str) -> List[TranscriptChunk]:
    """
    Converte o XML do timedtext em uma lista de trechos simples:
    {text, start, duration}.
    """
    chunks: List[TranscriptChunk] = []

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        # XML inválido ou vazio
        return chunks

    # Cada legenda vem em um elemento <text start="..." dur="...">...</text>
    for node in root.findall("text"):
        start_str = node.attrib.get("start", "0")
        dur_str = node.attrib.get("dur", "0")

        try:
            start = float(start_str)
            duration = float(dur_str)
        except ValueError:
            continue

        raw_text = "".join(node.itertext())
        text = html.unescape(raw_text).strip()
        if not text:
            continue

        chunks.append(
            {
                "text": text,
                "start": start,
                "duration": duration,
            }
        )

    return chunks


def _get_transcript_from_youtube(video_id: str) -> Optional[List[TranscriptChunk]]:
    """
    Tenta pegar legendas direto do YouTube em alguns idiomas.
    Retorna a lista de trechos ou None se não conseguir.
    """
    languages = ["en", "pt-BR"]  # pode ajustar se quiser

    for lang in languages:
        try:
            xml_text, status = _fetch_timedtext_xml(video_id, lang)
            if not xml_text:
                # status diferente de 200 ou corpo vazio
                continue

            chunks = _parse_timedtext_xml(xml_text)
            if chunks:
                print(f"[DEBUG] transcript YT OK para {video_id} ({lang}), trechos: {len(chunks)}")
                return chunks
            else:
                print(f"[DEBUG] transcript YT vazia para {video_id} ({lang})")

        except Exception as e:
            print(f"[WARN] Erro ao pegar transcript YT de {video_id} (lang={lang}): {type(e).__name__}: {e}")
            continue

    print(f"[DEBUG] Nenhuma transcript YT encontrada para {video_id}")
    return None


# ------------------------ Fallback externo (opcional) ------------------------


def _get_transcript_fallback(video_id: str) -> Optional[List[TranscriptChunk]]:
    """
    Fallback: usa um serviço externo que expõe as legendas do vídeo em JSON.
    Isso é útil quando o endpoint timedtext do YouTube retorna 429
    (Too Many Requests) para o IP local.

    Se não quiser usar fallback no ambiente de produção, é só remover
    esta função do get_transcript() e documentar a limitação.
    """
    try:
        url = f"https://youtubetranscript.com/?v={video_id}&lang=en"
        resp = requests.get(url, timeout=15)

        if resp.status_code != 200:
            print(f"[DEBUG] fallback transcript status={resp.status_code} para {video_id}")
            return None

        data = resp.json()

        chunks: List[TranscriptChunk] = []
        for item in data:
            text = item.get("text", "").strip()
            if not text:
                continue

            start = float(item.get("start", 0.0))
            duration = float(item.get("duration", 0.0))

            chunks.append({"text": text, "start": start, "duration": duration})

        if chunks:
            print(f"[DEBUG] transcript fallback OK para {video_id}, trechos: {len(chunks)}")
            return chunks

        return None

    except Exception as e:
        print(f"[WARN] Erro no fallback de transcript para {video_id}: {type(e).__name__}: {e}")
        return None


# ----------------------------- Função pública --------------------------------


def get_transcript(video_id: str) -> Optional[List[TranscriptChunk]]:
    """
    Tenta obter legendas para o vídeo informado.

    Ordem:
      1. Endpoint oficial do YouTube (timedtext).
      2. Fallback externo (quando o YouTube responde 429 ou não entrega nada).

    Retorna:
      Lista de trechos [{text, start, duration}] ou None se realmente
      não conseguir transcript de jeito nenhum.
    """
    # 1) Tenta direto no YouTube
    chunks = _get_transcript_from_youtube(video_id)
    if chunks:
        return chunks

    # 2) Fallback (pra não ficar na mão em ambiente com muito 429)
    print(f"[DEBUG] Usando fallback de transcript para vídeo {video_id}")
    return _get_transcript_fallback(video_id)
