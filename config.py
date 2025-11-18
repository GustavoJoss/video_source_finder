# config.py
#
# Centraliza configuração do projeto (por exemplo, chaves de API).

import os
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env, se existir
load_dotenv()

# Lê a chave da YouTube API do ambiente
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

if not YOUTUBE_API_KEY:
    # Erro direto e claro se a chave não tiver sido configurada
    raise RuntimeError(
        "YOUTUBE_API_KEY não definida. "
        "Crie um arquivo .env com YOUTUBE_API_KEY=SUACHAVE"
    )
