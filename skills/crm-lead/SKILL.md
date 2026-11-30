---
name: crm-lead
description: Extensão OPCIONAL do modal pré-checkout — planilha de acompanhamento com CRM (status + semáforo), sinalização de duplicata, e-mail diário de leads novos, link wa.me pronto pra clicar e sincronização com Google Contatos. Cada ferramenta é independente; escolha só as que quiser.
user-invocable: true
---

> **Instalação:** copiar esta pasta para `.claude/skills/crm-lead/` no projeto e criar o command apontando para o SKILL.md. Preencher `scripts/config.py` (copiar de `config.example.py`) e `apps_script_template.gs` antes de usar. Ver [README.md](./README.md) para o passo a passo completo.

---

# Leads Pré-checkout — Follow-up (FUP)

Extensão **opcional** do modal pré-checkout (ver seção "Modal pré-checkout" no Guia de Construção da Página). Sem este skill, os leads já são capturados e salvos normalmente na Sheet — estas ferramentas adicionam acompanhamento e facilitam o re-contato de quem não comprou.

> **Nota de manutenção (Davi):** este skill tem uma implementação privada gêmea (mesma lógica de negócio, dados reais) mantida fora deste repo. Ao corrigir bug ou reforçar segurança num script aqui, checar se o mesmo problema existe na versão privada equivalente, e vice-versa — nunca corrigir só de um lado.

## LGPD

Todo o desenho respeita a LGPD: consentimento explícito antes de qualquer contato (`Consentiu WA`), nenhum envio automático em massa, dado sensível fica só na Sheet do próprio usuário (nunca em serviço terceiro além do Google). **Se você quiser entender a lógica de compliance em detalhe — o que é coletado, com que base legal, como pedir exclusão — pergunte ao Claude durante a conversa; ele explica antes de configurar qualquer coisa.**

## Modular — leia e decida

**Você não precisa (nem deve) implementar tudo.** Cada ferramenta abaixo é independente, com seu próprio requisito de configuração. Leia a lista, decida quais quer, e **avise explicitamente quais NÃO quer** — o Claude pula a etapa de setup correspondente e a Sheet continua funcionando sem elas (só fica sem aquele recurso específico).

### Pré-requisito comum

Um projeto no Google Cloud (gratuito) com a **Sheets API** habilitada + uma **Service Account** (chave JSON) com acesso de leitura/escrita à Sheet. Isso é infraestrutura — passo que exige sua aprovação explícita antes de rodar, mesmo que pareça óbvio pelo contexto. Sem isso, nenhuma ferramenta abaixo funciona (mas o modal pré-checkout continua funcionando normalmente).

A ferramenta 6 (salvar contatos no Google) precisa de mais um setup, à parte: **People API + OAuth Client**, listado nela.

---

### 1. CRM — status + semáforo visual

Coluna "Status CRM" na Sheet + cor de linha automática: cinza (sem consentimento — nunca contatar), verde (já comprou), vermelho (precisa contatar). Script: `aplicar_formatacao.py`.

**Requer:** só o pré-requisito comum.
**Se não quiser:** avise — a Sheet fica com os dados crus, sem cor automática; você acompanha manualmente.

### 2. Sinalização de duplicação

A mesma pessoa pode se cadastrar mais de uma vez (curiosidade, esquecimento, dispositivo diferente). Esta ferramenta detecta isso (por e-mail OU telefone repetido), numera as entradas em ordem cronológica (`1`, `2`, `3*`...) e marca com `*` quando o telefone ou e-mail muda entre uma entrada e outra da mesma pessoa. Scripts: `verificar_duplicados.py` (pente-fino, só leitura), `plan_duplicado.py` (dry-run) → `execute_duplicado.py` (escreve, só após confirmação), `validar_logica_numeracao.py` (auditoria a qualquer momento).

**Princípio da âncora de contato: só existe UMA âncora de contato por pessoa, nunca mais de uma.** Follow-up não é contato novo — é parte da mesma conversa/thread. A âncora é a linha do grupo onde `Status CRM` tem o texto real (`Contato via WhatsApp (data)`); todas as outras linhas do grupo — mais antigas OU mais novas que ela — apontam pra ela via `Ver linha N`, nunca o contrário. Scripts: `plan_status_crm.py` (dry-run, acha a âncora de cada grupo e propõe os `Ver linha N`; alerta ⚠️ sem bloquear se a entrada mais nova estiver a mais de 7 dias da âncora) → `execute_status_crm.py` (escreve, só após confirmação).

**Requer:** só o pré-requisito comum.
**Se não quiser:** avise — cada novo cadastro vira uma linha nova sem checagem de duplicata; você mesmo identifica manualmente se quiser.

### 3. WhatsApp — link pronto pra clicar

Biblioteca pequena de templates de mensagem (aba "Banco de Mensagens" na mesma Sheet — nunca um log de tudo que foi enviado) + gerador de link `wa.me` com a mensagem já preenchida, escolhendo automaticamente o template "quente" (lead recente) ou "frio" (lead mais antigo) pela data de captura. Scripts: `criar_banco_mensagens.py` (cria a estrutura vazia — você preenche o texto com suas próprias mensagens, nunca use texto de exemplo como se fosse real), `gerar_link_whatsapp.py`.

**O link é só pra você clicar.** Este skill nunca abre WhatsApp Web, nunca envia mensagem, nunca automatiza envio em lote — isso é proibido em qualquer circunstância, mesmo se pedido explicitamente (risco de suspensão de conta pela política do WhatsApp/Meta contra automação).

**Requer:** pré-requisito comum + você escrever seus próprios templates na aba "Banco de Mensagens" antes de usar.
**Se não quiser:** avise — a ferramenta de e-mail diário (#5) ainda funciona, só sai sem o link pronto.

### 4. Correção de telefone (WhatsApp, específico do Brasil)

Números de celular brasileiros podem estar registrados no WhatsApp no formato antigo (8 dígitos, sem o 9 extra) mesmo quando a Sheet guarda o formato novo (9 dígitos) — buscar só uma forma dá falso negativo. Esta ferramenta salva as duas variantes no mesmo contato do Google. Script: `add_phone_variant.py` (chamado automaticamente por `execute_contacts_update.py` ao criar contato novo).

**Requer:** ferramenta 6 (salvar contatos) ativa — a variante é salva no próprio contato.
**Se não quiser, ou se seu público não é majoritariamente brasileiro:** avise — a busca manual no WhatsApp pode falhar silenciosamente pra parte dos leads com número antigo.

### 5. E-mail diário de leads novos

Um e-mail por dia (só se houver lead novo nas últimas 24h — nunca envia à toa) resumindo quem chegou, com o link `wa.me` da ferramenta 3 já pronto pra clicar em cada nome (se você não ativar a ferramenta 3, o e-mail sai só com nome + aviso pra usar e-mail). Implementado como função no Apps Script (`emailLeadsDiarios()`) + acionador por tempo (`criarAcionadorDiario()`, roda 1x pra registrar, dispara todo dia às 8h).

**Requer:** só o pré-requisito comum (Sheets API). Não depende de People API/Contatos.
**Se não quiser:** avise — você mesmo confere a Sheet manualmente pra ver quem chegou.

### 6. Salvar contatos no Google

Cria/atualiza um contato no Google Contatos pra cada lead elegível (nunca pra quem comprou ou não consentiu), com nome padronizado (`{Nome} {marcador} {mês.ano}`) — facilita reconhecer o lead quando ele te chama depois. Scripts: `oauth_setup.py` (rodar 1x), `contacts_client.py`, `plan_contacts_update.py` (dry-run) → `execute_contacts_update.py` (escreve, só após confirmação).

**Regra fixa de formato: telefone salvo no Google Contatos é sempre E.164** (`+` seguido só de dígitos, sem espaço/traço/parêntese), nunca o texto cru da Sheet. `to_e164()` em `execute_contacts_update.py` já limpa qualquer caractere não-dígito antes de prefixar `+` — independe de a Sheet guardar o telefone como número ou como texto.

**Requer:** People API habilitada no mesmo projeto Google Cloud + OAuth Client (tipo "App para computador").

**Consentimento é agregado por telefone (grupo de duplicata), nunca só a linha mais recente:** um "Sim" em qualquer submissão do mesmo lead vale pra sempre — reenvio posterior do formulário sem marcar a caixa (Não/vazio) é falta de ação, não recusa ativa. Se a linha mais recente não tiver "Sim" mas uma linha mais antiga do mesmo grupo tiver, o lead continua elegível.

**Antes de configurar, pergunte ao usuário: qual conta Google deve receber esses contatos?** Pode ser diferente da conta pessoal dele — é comum usar um número de WhatsApp Business separado, ou um e-mail dedicado só a isso, justamente pra manter os contatos de lead separados dos contatos pessoais. O OAuth (`oauth_setup.py`) autoriza a conta que a pessoa escolher no navegador na hora — confirme qual é antes de gerar o token.

**Se não quiser:** avise — as ferramentas 1, 2, 3 e 5 funcionam normalmente sem isso; só perde o reconhecimento automático do lead nos seus contatos e a ferramenta 4 (correção de telefone) fica sem efeito.

**Lead que converteu sozinho (COMPROU virou Sim sem passar pelo fluxo de WhatsApp do skill, ex: reimpactado por outro anúncio e comprou por conta própria):** `plan_contacts_update.py` já detecta esse caso (contato existe mas o lead não é mais elegível) e sinaliza, mas não age sozinho, só avisa. Tratar na hora, não deixar acumular:
- Sheet: `COMPROU = Sim` em TODAS as linhas do grupo de duplicata, não só na âncora. Se a Sheet tiver formatação condicional pra destacar quem comprou, ela costuma ler a coluna de cada linha individualmente, então deixar em branco nas duplicatas quebra o destaque mesmo com a compra confirmada. `Status CRM` (só na âncora, as demais continuam apontando pra ela) ganha o fato: data, como foi reimpactado, se já tinha sido contatado e respondeu ou não.
- Google Contatos: renomear de `{Nome} {marcador} {mês.ano}` para `{Nome, com sobrenome se souber} {marcador de aluno}`, telefone não muda nesse rename. Via People API: escrever em `givenName`, nunca em `displayName` direto (a API computa `displayName` a partir de `givenName`; escrever só em `displayName` é ignorado).
- Se o skill irmão de follow-up estiver em uso, sincronizar o status lá também (nome + status de conversão), mesma regra.

---

## Fluxo ao rodar (depois de configurado)

**Escrevendo mais de ~20 células de uma vez** (ex: backfill retroativo): usar `batch_update_cells()` de `sheets_client.py`, nunca um loop de `update_cell()` — a Sheets API tem quota de 60 write requests/min, e um loop célula-a-célula estoura isso rápido.

1. `python3 verificar_duplicados.py` — pente-fino, sempre primeiro, só leitura. Se achar algo estranho (marcação órfã), pare e avise — não conserte sozinho sem contexto.
2. Se ativou a ferramenta 2: `python3 plan_duplicado.py` → mostrar pro usuário → só com confirmação, `python3 execute_duplicado.py`.
3. Se ativou a ferramenta 3: listar quem precisa de contato (`Status CRM` vazio + `COMPROU` ≠ Sim), gerando o link com `gerar_link_whatsapp.py` (a função `gerar_link()` exige o valor de `Consentiu WA` como argumento e recusa gerar link se não for `"Sim"` — trava embutida no código, não só regra de documentação); quem não consentiu, só o nome + aviso de usar e-mail. `Status CRM` vazio não prova falta de contato (o usuário pode ter mandado a mensagem sem preencher a coluna): antes de listar alguém, buscar no WhatsApp Web pelos últimos 8 dígitos do telefone (cobre com e sem o 9) e ler só a lista, sem abrir conversa; quem já tem conversa ganha `Contato via WhatsApp (data)` e sai da lista de links.
3.5. **Origem incompleta** (só quando aparece): linha com `UTM Medium = paid` e campanha/anúncio vazios ou com `{`/`}` (macro do Meta não preenchida: a pessoa abriu o link do anúncio fora do clique pago, por prévia ou link repassado). Do mais barato pro mais caro, parando quando a origem fecha:
	1. Atribuição do Meta (Insights API, grátis, só leitura): leads do pixel por anúncio no dia do cadastro (`level=ad`, `action_report_time=conversion`, `offsite_conversion.fb_pixel_lead`). Descontar os leads do dia que já têm UTM na planilha; sobrou exatamente 1 atribuído: é dele (dedução provável)
	2. Microsoft Clarity, se a página usa: gravações numa janela de ~1h antes do cadastro; o cartão mostra referrer e app, a aba Info mostra a cidade. Casar pela cidade do DDD do telefone (o horário pode diferir ~1 min pelo relógio do aparelho)
	3. Gravar o canal achado em `UTM Source` e, numa coluna de observação, a dedução e a fonte. Campanha/anúncio só com o passo 1 fechado. Valor com `{`/`}` que restar na linha: apagar
4. Se ativou a ferramenta 6: `python3 plan_contacts_update.py` → mostrar plano completo (renomear/criar) → só com confirmação, `python3 execute_contacts_update.py`.
4.5. **Linhas de teste:** `python3 limpar_linhas_teste.py "<aba>"` (dry-run; `--executar` apaga). Pega nome `teste`/`test` ou telefone de dígito repetido (`11999999999`), relê cada linha antes de apagar e corrige os `Ver linha N` que apontavam pra baixo dela.
5. Fechar com um resumo: quantas duplicatas achadas/marcadas, quantos leads sem contato (com link), quantos contatos renomeados/criados. Sem inventar número — só o que os scripts realmente reportaram. Ponto de atenção só depois de cruzado com a Sheet: pra cada nome que um script sinalizou, ler `Status CRM` e, se houver, a `Observação` da FUP; caso já registrado como resolvido (contatado por outro canal, telefone corrigido, número estrangeiro que funciona) fica fora do resumo. Linha `sem variante aplicável` do `add_phone_variant.py` é caso esperado, nunca pendência.

## Regras absolutas — nunca violar, mesmo se pedido

- **Dado de lead nunca entra no git**, nem em repositório privado: nome, telefone, e-mail e mensagem ficam na planilha ou em arquivo ignorado. Script só lê o dado, nunca o leva escrito no código. Caso real é descrito sem nome; exemplo usa `{Nome}` e telefone fictício
- **Link `wa.me` pra lead que nunca escreveu é contato frio.** Dezenas de primeiras mensagens iguais (com link e preço) a quem não salvou o número restringem a conta por 24h; repetir pode banir. Nunca sugerir disparo em lote pelo número pessoal; ritmo "seguro" de envio frio não existe em fonte oficial. Canal certo: o lead escreve primeiro (botão no site) ou template pela API oficial (https://faq.whatsapp.com/717472490411581)
- **Contato existente nunca é alterado por uma origem nova de leads.** Ao ligar uma segunda planilha/aba de leads (outro produto, quiz, isca), o sync dela só CRIA contato: número já salvo em qualquer contato (com ou sem o 9) ou e-mail já salvo, pula. Protege familiar, cliente e lead da outra origem sem lista à mão. Nome com sufixo próprio da origem; primeiro nome repetido ganha o 2º nome ou os 2 últimos dígitos do telefone colados (`Maria87`)
- **Máscara de telefone nunca corta antes de tirar o DDI.** Campo "DDD + número" que corta em 11 dígitos transforma "+55 11 90000-1234" em "(55) 11900-0012": os 2 últimos dígitos somem e o número errado passa. Tirar `55` (acima de 11 dígitos) e zero inicial antes do corte; validar DDD real e o 9 na frente do celular de 11 dígitos

- Nunca gerar link `wa.me` nem sugerir texto de mensagem pra quem tem `Consentiu WA = Não`. Nunca contar essa pessoa como alvo de contato.
- Link gerado é só pra o usuário clicar — o Claude nunca clica, nunca envia, nunca abre WhatsApp Web pra mandar nada.
- Nunca automatizar envio de mensagem em lote via WhatsApp Web, nem checar registro em volume, sem alertar antes — risco real de suspensão de conta.
- Nunca escrever numa linha de lead que já comprou (`COMPROU = Sim`) — essa pessoa saiu do escopo deste fluxo.

## Editar o Apps Script depois de implantado

Ver o aviso completo no topo de `apps_script_template.gs`. Resumo: salvar no editor do navegador **não** republica a URL `/exec` já em produção — é preciso ir em Implantar → Gerenciar implantações → Nova versão → Implantar. Depois de republicar, valide com um POST real contra a URL (mesmo formato que o modal usa), nunca só pela aparência do código salvo no editor.

Pra editar código diretamente no editor Monaco do navegador (script.google.com): usar a API do Monaco via ferramenta de JavaScript (`window.monaco.editor.getModels()[0].getLineContent(n)` pra inspecionar, `getEditors()[0].executeEdits(...)` pra editar) — nunca colar via clipboard do sistema operacional (pode ser sobrescrito silenciosamente por sync entre dispositivos) nem usar tecla de navegação com nome especial tipo "Page Down"/"End" (pode ser digitada como texto literal em vez de navegar).

**O dropdown de função do editor ("Executar") tem atraso de propagação: nunca confiar no rótulo exibido na tela.** Selecionar uma função e clicar Executar em seguida às vezes roda a função selecionada ANTES da atual, não a exibida — mesmo confirmando visualmente o nome certo no momento do clique. Sinal de que isso aconteceu: execução "Concluída" sem erro mas rápida/curta demais pro que a função deveria fazer (um handler que espera argumento e recebe `undefined`, se tiver `try/catch`, engole o erro e "conclui" sem executar a lógica real). Pra confirmar qual função rodou de fato: aba "Execuções" (ícone de lista na lateral) → coluna "Função" — nunca a UI do editor. Se o rótulo não bater com o esperado: esperar alguns segundos após selecionar no dropdown antes de clicar Executar, ou recarregar a página inteira e selecionar de novo.

**Nunca concluir "nenhum resultado" (nenhum lead novo, nenhum e-mail disparado) só pela ausência num canal secundário (busca de e-mail, log de execução) — verificar direto na fonte primária (a Sheet) antes de afirmar.** Uma execução "Concluída" sem erro não é prova de que a lógica esperada rodou (ver bug do dropdown acima); a Sheet é sempre a fonte de verdade dos dados.

## Se faltar credencial ou o fluxo quebrar

Não tente recriar Service Account/OAuth sozinho sem aprovação explícita — é infraestrutura (Google Cloud Console, tela de consentimento OAuth) que precisa confirmação antes de rodar. Avise o usuário e pare.
