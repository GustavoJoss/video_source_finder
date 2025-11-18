# core.py
#
# Contém a lógica principal:
# - buscar vídeos candidatos
# - pegar transcript
# - quebrar em janelas
# - calcular similaridade
# - escolher o melhor match

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from youtube_client import search_videos
from transcript_client import get_transcript, TranscriptChunk
from similarity import fuzzy_score


@dataclass
class Window:
    """
    Representa uma janela de texto contínuo da transcript.
    """
    text: str
    start: float  # segundo inicial
    end: float    # segundo final


@dataclass
class WindowMatch:
    """
    Representa uma janela que deu match com o snippet, junto com o score.
    """
    video_id: str
    window: Window
    score: float


def build_windows(
    transcript: List[TranscriptChunk],
    window_seconds: int = 45,
    overlap_seconds: int = 10,
) -> List[Window]:
    """
    Quebra a transcript em janelas de até window_seconds, com overlap entre elas.

    Ideia:
    - juntar vários trechos até estourar o tempo máximo da janela
    - quando estoura, fecha a janela e começa outra um pouco antes (overlap)
    """
    if not transcript:
        return []

    windows: List[Window] = []
    current_text_parts: List[str] = []

    window_start = transcript[0]["start"]
    current_end = window_start

    for chunk in transcript:
        start = chunk["start"]
        end = start + chunk["duration"]

        # Se o próximo chunk ainda cabe na janela atual, apenas acumula
        if end - window_start <= window_seconds:
            current_text_parts.append(chunk["text"])
            current_end = end
        else:
            # Fecha a janela atual
            window_text = " ".join(current_text_parts)
            windows.append(Window(text=window_text, start=window_start, end=current_end))

            # Começa nova janela, recuando um pouco (overlap)
            window_start = max(start - overlap_seconds, 0)
            current_text_parts = [chunk["text"]]
            current_end = end

    # Última janela
    if current_text_parts:
        window_text = " ".join(current_text_parts)
        windows.append(Window(text=window_text, start=window_start, end=current_end))

    return windows


def seconds_to_time_str(seconds: float) -> str:
    """
    Converte segundos em string HH:MM:SS.
    """
    s = int(seconds)
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    return f"{h:02d}:{m:02d}:{sec:02d}"


def best_window_for_video(snippet: str, video_id: str) -> Optional[WindowMatch]:
    """
    Para um único vídeo:
    - pega transcript
    - monta janelas
    - escolhe a janela com maior similaridade
    """
    transcript = get_transcript(video_id)
    if not transcript:
        print(f"[DEBUG] Sem transcript para vídeo {video_id}")
        return None

    windows = build_windows(transcript)
    if not windows:
        print(f"[DEBUG] Sem janelas geradas para vídeo {video_id}")
        return None

    best: Optional[WindowMatch] = None

    for w in windows:
        score = fuzzy_score(snippet, w.text)
        if best is None or score > best.score:
            best = WindowMatch(video_id=video_id, window=w, score=score)

    if best:
        print(f"[DEBUG] Melhor janela para {video_id}: score={best.score:.2f}")
    return best


def find_video_source(snippet: str) -> Optional[Dict[str, Any]]:
    """
    Pipeline completo:
    - busca alguns vídeos no YouTube com base no snippet
    - para cada vídeo, avalia qual janela tem melhor match
    - escolhe globalmente a melhor janela entre todos os vídeos
    - retorna metadados do vídeo e timestamps
    """
    # Busca vídeos candidatos
    candidate_videos = search_videos(snippet, max_results=2)
    if not candidate_videos:
        return None

    global_best: Optional[WindowMatch] = None

    for video_id in candidate_videos:
        match = best_window_for_video(snippet, video_id)
        if match is None:
            continue
        if global_best is None or match.score > global_best.score:
            global_best = match

    # Se nada teve score minimamente aceitável, considera que não encontramos
    if global_best is None:
        print("[DEBUG] Nenhum match encontrado em nenhum vídeo")
        return None

    print(f"[DEBUG] Melhor match global: vídeo={global_best.video_id}, score={global_best.score:.2f}")

    # enquanto estamos ajustando, vamos usar um threshold mais baixo
    if global_best.score < 30.0:
        return None

    return {
        "video_id": global_best.video_id,
        "timestamp_start": seconds_to_time_str(global_best.window.start),
        "timestamp_end": seconds_to_time_str(global_best.window.end),
        # campos extras úteis pra debug, se quiser:
        # "score": global_best.score,
        # "matched_text": global_best.window.text,
    }
