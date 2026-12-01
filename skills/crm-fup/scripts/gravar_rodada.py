"""Grava o resultado da rodada na planilha, lendo tudo de um JSON. Script fixo: o dado
fica só no JSON, nunca no comando, e nenhuma rodada precisa de script novo.

Uso:
  python3 gravar_rodada.py rodada_AAAA-MM-DD.json             prévia, não grava
  python3 gravar_rodada.py rodada_AAAA-MM-DD.json --executar  grava (só depois da confirmação)
  python3 gravar_rodada.py exemplo_rodada.json                prévia com o exemplo fictício

O JSON fica na pasta de dados (dados_crm.py). Seções, todas opcionais:
  captura        nome do arquivo de captura da rodada (grava o trecho literal na FUP)
  fup            lista de atualizações (campos em fup_update_rows.py)
  dores_desejos  linhas novas, {"nome da coluna": valor}; "#" é preenchido sozinho
  objecoes       idem
  celulas        ajuste em linha existente de qualquer aba:
                 {"aba", "telefone", "coluna", "valor"} muda todas as linhas desse telefone;
                 "linhas": [N] limita a algumas delas, e "coluna_id" troca a coluna
                 de casamento (padrão "Telefone")
Coluna, aba ou telefone desconhecido interrompe tudo antes de gravar qualquer coisa.
"""
import json
import sys

from dados_crm import EXEMPLO, caminho
from fup_update_rows import apply_updates
from identidade import canon_tel
from sheets_client import col_letter, get_all_rows, get_service
import config

ABAS_NOVAS = {"dores_desejos": config.DORES_DESEJOS_TAB, "objecoes": config.OBJECOES_TAB}
SECOES = {"captura", "fup", "celulas", *ABAS_NOVAS}


def linhas_novas(aba, itens):
    cab, linhas = get_all_rows(f"'{aba}'")
    for item in itens:
        estranhas = set(item) - (set(cab) - {"#"})
        if estranhas:
            sys.exit(f"Aba {aba}: coluna desconhecida ou automática: {', '.join(sorted(estranhas))}")
    i = cab.index("#")
    maior = max((int(l[i]) for l in linhas if len(l) > i and l[i].isdigit()), default=0)
    return [[str(maior + n) if c == "#" else item.get(c, "") for c in cab] for n, item in enumerate(itens, 1)]


def ajustes(itens):
    out, abas = [], {}
    for x in itens:
        aba, chave = x["aba"], x.get("coluna_id", "Telefone")
        cab, linhas = abas.get(aba) or abas.setdefault(aba, get_all_rows(f"'{aba}'"))
        if chave not in cab or x["coluna"] not in cab:
            sys.exit(f"Aba {aba}: falta a coluna {chave} ou {x['coluna']}")
        k, c = cab.index(chave), cab.index(x["coluna"])
        alvo = canon_tel(x["telefone"])
        achadas = [n for n, l in enumerate(linhas, 2) if alvo and len(l) > k and canon_tel(l[k]) == alvo]
        usar = x.get("linhas", achadas)
        if not usar or set(usar) - set(achadas):
            sys.exit(f"Aba {aba}: telefone sem linha, ou linha pedida de outra pessoa. Linhas desse telefone: {achadas}")
        for n in usar:
            antes = linhas[n - 2][c] if len(linhas[n - 2]) > c else ""
            out.append((aba, f"{col_letter(c)}{n}", x["coluna"], antes, x["valor"]))
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--executar"]
    executar = "--executar" in sys.argv
    if len(args) != 1 or args[0].startswith("-"):
        sys.exit(__doc__)
    arq = caminho(args[0], exemplo=True) if args[0] != EXEMPLO.name else EXEMPLO
    if executar and arq == EXEMPLO:
        sys.exit("Recusado: o exemplo é fictício e nunca vai pra planilha")
    d = json.loads(arq.read_text())
    if set(d) - SECOES:
        sys.exit(f"Seção desconhecida: {', '.join(sorted(set(d) - SECOES))}")

    # 1. monta e confere tudo; 2. mostra; 3. só então grava
    novas = {aba: linhas_novas(aba, d[s]) for s, aba in ABAS_NOVAS.items() if d.get(s)}
    celulas = ajustes(d.get("celulas", []))
    if d.get("fup"):
        apply_updates(d["fup"], d.get("captura"))
    for aba, linhas in novas.items():
        print(f"\n{aba}: {len(linhas)} linha(s) nova(s)")
        for l in linhas:
            print("  + " + " | ".join(str(v) for v in l if v))
    if celulas:
        print(f"\nAjustes: {len(celulas)} célula(s)")
        for aba, a1, coluna, antes, depois in celulas:
            print(f"  {aba}!{a1} ({coluna}): {antes!r} -> {depois!r}")
    if not executar:
        print("\nPrévia: nada foi gravado. Gravar com --executar, só depois da confirmação.")
        return

    valores = get_service().spreadsheets().values()
    if d.get("fup"):
        apply_updates(d["fup"], d.get("captura"), executar=True)
    for aba, linhas in novas.items():
        valores.append(spreadsheetId=config.SHEET_ID, range=f"'{aba}'!A1", valueInputOption="RAW",
                       insertDataOption="INSERT_ROWS", body={"values": linhas}).execute()
    if celulas:
        valores.batchUpdate(spreadsheetId=config.SHEET_ID, body={"valueInputOption": "RAW", "data": [
            {"range": f"'{aba}'!{a1}", "values": [[depois]]} for aba, a1, _, _, depois in celulas]}).execute()
    print(f"\nGravado: {len(d.get('fup', []))} atualização(ões) da FUP, {sum(map(len, novas.values()))} linha(s) nova(s), {len(celulas)} ajuste(s).")


if __name__ == "__main__":
    main()
