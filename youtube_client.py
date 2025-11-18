# youtube_client.py
#
# Fala com a YouTube Data API para buscar vídeos relacionados ao snippet.

import urllib.parse
import requests
from typing import List

from config import YOUTUBE_API_KEY


def search_videos(snippet: str, max_results: int = 5) -> List[str]:
    """
    Faz uma busca simples na YouTube Data API usando o trecho de texto.
    Retorna uma lista de IDs de vídeos.

    snippet: trecho de fala que você quer localizar.
    max_results: quantos vídeos candidatos considerar.
    """
    base_url = "https://www.googleapis.com/youtube/v3/search"

    params = {
        "key": YOUTUBE_API_KEY,
        "part": "snippet",
        "q": snippet,
        "type": "video",
        "maxResults": max_results,
    }

    # Monta a URL com query string
    url = f"{base_url}?{urllib.parse.urlencode(params)}"

    resp = requests.get(url, timeout=15)
    resp.raise_for_status()

    data = resp.json()
    video_ids = []

    for item in data.get("items", []):
        vid = item.get("id", {}).get("videoId")
        if vid:
            video_ids.append(vid)

    return video_ids
