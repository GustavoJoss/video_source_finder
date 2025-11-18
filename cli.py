# cli.py
#
# Interface de linha de comando usando Typer.
# Exemplo de uso:
#   python cli.py find "trecho de vídeo que você quer localizar"

import json
import typer

from core import find_video_source

app = typer.Typer(help="Ferramenta para localizar de qual vídeo vem um trecho de texto.")


@app.command()
def find(snippet: str = typer.Argument(..., help="Trecho de fala que você quer localizar.")):
    """
    Busca o vídeo e o intervalo de tempo onde esse trecho aparece.
    """
    if not snippet.strip():
        typer.echo("Você precisa informar um trecho de texto não vazio.", err=True)
        raise typer.Exit(code=1)

    typer.echo("Procurando vídeos... (isso pode levar alguns segundos)")

    result = find_video_source(snippet)

    if not result:
        typer.echo("Nenhum vídeo encontrado com confiança suficiente.")
        raise typer.Exit(code=0)

    # Imprime o resultado em JSON bonitinho
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    app()
