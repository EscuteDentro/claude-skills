"""Onde ficam os arquivos com dado de lead (capturas, achados, rodadas, resultado do diff).

Sempre fora de qualquer repositório git: nome simples vira arquivo em PASTA;
caminho dentro de um repositório é recusado. O código fica aqui, o dado fica lá.
"""
import os
import sys
from pathlib import Path

import config

PASTA = Path(os.environ.get("CRM_DADOS") or config.PASTA_DADOS).expanduser()
EXEMPLO = Path(__file__).resolve().parent / "exemplo_rodada.json"


def caminho(nome, exemplo=False):
    """Caminho conferido. `exemplo=True` aceita o exemplo fictício do repositório (só teste e prévia)."""
    p = Path(nome).expanduser()
    if exemplo and p.resolve() == EXEMPLO:
        return EXEMPLO
    if not p.is_absolute():
        p = PASTA / p
    p = p.resolve()
    if any((pai / ".git").exists() for pai in p.parents):
        sys.exit(f"Recusado: {p.name} tem dado de lead e está dentro de um repositório git. Mover pra {PASTA}")
    if p.parent == PASTA.resolve():
        PASTA.mkdir(mode=0o700, parents=True, exist_ok=True)
    return p
