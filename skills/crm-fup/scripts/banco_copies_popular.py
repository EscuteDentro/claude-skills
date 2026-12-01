"""Grava a aba Banco de Copies: síntese de Dores e Desejos agrupada por
Categoria, com fontes rastreáveis e hook sugerido.

A síntese fica num JSON na pasta de dados (dados_crm.py), nunca neste script:
  python3 banco_copies_popular.py banco_copies_AAAA-MM-DD.json             prévia
  python3 banco_copies_popular.py banco_copies_AAAA-MM-DD.json --executar  grava
Formato: lista de {"nome da coluna": valor}, com as colunas de HEADERS. Substitui
a aba a partir da linha 1; linha antiga além do tamanho novo continua lá.

Síntese exige leitura humana/IA (contagem de string não agrupa por padrão).
Regras de agrupamento:
- Respeitar a Categoria já atribuída em Dores e Desejos como eixo primário:
  não juntar padrões de categorias diferentes num hook só.
- "Leads distintos" é o número de PESSOAS que confirmam o padrão, nunca o de
  linhas: o mesmo lead pode ter mais de uma.
- Relato indireto (sobre terceiro) entra como sinal de mercado, com "Hook
  sugerido" vazio e aviso na Observação: nunca vira citação direta de lead.
- Se houver manual de hooks (config.MANUAL_HOOKS_PATH), aplicar no "Hook
  sugerido": sensorial e específico, nunca frase que serviria pra qualquer um.
"""
import json
import sys

from dados_crm import caminho
from sheets_client import get_service
import config

HEADERS = [
    "Categoria", "Padrão", "Leads distintos",
    "Fontes (linhas D&D)", "Hook sugerido", "Frase(s) de referência", "Observação",
]


def main():
    args = [a for a in sys.argv[1:] if a != "--executar"]
    if len(args) != 1 or args[0].startswith("-"):
        sys.exit(__doc__)
    itens = json.loads(caminho(args[0]).read_text())
    for item in itens:
        if set(item) - set(HEADERS):
            sys.exit(f"Coluna desconhecida: {', '.join(sorted(set(item) - set(HEADERS)))}")
    linhas = [[item.get(h, "") for h in HEADERS] for item in itens]
    for l in linhas:
        print("  " + " | ".join(str(v) for v in l if v))
    if "--executar" not in sys.argv:
        print(f"{len(linhas)} padrão(ões). Prévia: nada foi gravado. Gravar com --executar, só depois da confirmação.")
        return
    get_service().spreadsheets().values().update(
        spreadsheetId=config.SHEET_ID, range=f"{config.BANCO_COPIES_TAB}!A1",
        valueInputOption="RAW", body={"values": [HEADERS] + linhas},
    ).execute()
    print(f"{len(linhas)} padrão(ões) gravado(s).")


if __name__ == "__main__":
    main()
