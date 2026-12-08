# Aulas de Inglês para a Família

Coleção aberta de **89 aulas originais de inglês** feitas para a nossa família (e abertas a quem quiser aprender), do **zero (Pre-A1) ao B2** (CEFR), prontas para **imprimir em A4** ou **fazer na tela** (exercícios interativos com correção) — incluindo o módulo **Inglês do zero** (16 aulas bem básicas), o módulo especial **Travel English** (10 aulas para viagem) e o módulo **Music** (9 aulas com músicas do U2, de Elvis Costello e clássicos da disco).

**Site:** https://topera-020.github.io/english-lessons/

- Módulo **Inglês do zero** (Pre-A1, 16 aulas: cumprimentos, números, alfabeto, cores, família, comida, casa, dias, meses, roupas, tempo, sentimentos, frases de sobrevivência, cidade), com explicações em português e som aproximado de cada palavra
- 4 módulos por nível (A1 · A2 · B1 · B2, 54 aulas) + módulo especial **Travel English** (10 aulas: hotel, check-in/check-out, aeroporto e avião, táxi, restaurante, direções e transporte, dinheiro e gorjeta, emergências e farmácia, compras, parques temáticos)
- Módulo **Music** (9 aulas, A1–A2): *Beautiful Day*, *Where the Streets Have No Name*, *I Still Haven't Found What I'm Looking For*, *One*, *Vertigo*, *With or Without You* (U2) *She* (Elvis Costello), *It's Raining Men* (The Weather Girls) e *I Will Survive* (Gloria Gaynor). Cada aula traz o vídeo oficial e o link da letra no Letras.mus.br, resumo, vocabulário, gramática e exercícios — **sem reproduzir a letra** (direito autoral)
- Cada aula marca o foco: vocabulário, gramática, leitura, escuta, escrita, conversação, pronúncia
- Cabeçalho para o aluno (nome/data), objetivos, explicação com exemplos e tabelas
- Exercícios variados: lacunas, múltipla escolha, ligar colunas, verdadeiro/falso, ordenar, reescrever, classificar, leitura com perguntas, role-play, conversação e produção escrita
- Exercícios interativos na tela: responda, clique em **Verificar** e veja a nota e as respostas certas (as respostas ficam salvas no navegador; a impressão sai em branco)
- Gabarito em página separada na impressão (opcional: desmarque "Imprimir com gabarito" para a versão do aluno)
- Exercícios de escuta com áudio por síntese de voz do navegador e transcrição no gabarito
- Índice com filtros por módulo, nível, foco, assunto e busca (os filtros ficam na URL, ex.: `?modulo=travel` ou `?nivel=A2&foco=escuta`)

## Estrutura

```
build.py              gerador do site (Python 3.9+, só biblioteca padrão)
content/
  lessons/*.md        uma aula por arquivo (st-01.md … st-16.md, a1-01.md … b2-12.md, tr-01.md … tr-10.md)
  modules.json        módulos (nível ou temáticos: "badge" = rótulo curto, "special": true = destaque no índice)
  images.json         imagens do Wikimedia Commons (URL, autor, licença, texto alternativo)
  family_scenes.json  texto alternativo (inglês) das cenas da família
static/family/        ilustrações da família em WebP (cenas por aula e retratos)
tools/import_family_art.py  converte as ilustrações (JPG -> WebP) e atualiza family_scenes.json
  sobre.md            página "Sobre" (referências e licenças)
static/               CSS (tela + impressão A4) e JS compartilhados
docs/                 site gerado — publicado pelo GitHub Pages (não edite à mão)
```

## Como gerar o site

```bash
python build.py
```

O script valida as aulas (campos obrigatórios, focos, módulos, respostas de múltipla escolha, imagens) e para com erro se encontrar problemas. Para visualizar localmente:

```bash
cd docs && python -m http.server 8000
```

## Formato de uma aula

Front matter + explicação em Markdown simplificado + exercícios iniciados por `@ex`:

```text
---
id: a1-02                      # igual ao nome do arquivo
title: I am, you are — the verb "to be"
title_pt: O verbo "to be"
level: A1
module: a1                     # id em modules.json
topics: Gramática: to be; Informações pessoais   # separados por ;
focus: gramatica, escrita      # vocabulario, gramatica, leitura, escuta, escrita, conversacao, pronuncia
duration: 60 min
image: family                  # opcional, chave de images.json
objectives:
- Usar am / is / are
---
## Título de seção
Parágrafo com **negrito**, *itálico* e ~~riscado~~.
| tabela | simples |
| --- | --- |
> exemplo em inglês (caixa de exemplos)
! dica ou alerta
- word = palavra            (lista com " = " vira glossário)

@ex gap | Instruction in English. | Instrução em português.
bank: am, is, are             # quadro de palavras (opcional)
- My name ___ Ana. => is      # ___ vira lacuna; => resposta (gabarito)
```

Tipos de exercício (`@ex tipo | instrução | instrução PT`):

| Tipo | Item | Observação |
| --- | --- | --- |
| `gap` | `- frase com ___ => resposta` | para texto com lacunas numeradas, escreva o texto e use itens `- => resposta` |
| `mc` | `- frase [a \| b \| c] => b` | a resposta precisa estar entre as opções |
| `match` | `- esquerda == direita` | a coluna da direita é embaralhada de forma determinística |
| `tf` | `- afirmação => T` ou `=> F (correção)` | |
| `order` | `- palavras / embaralhadas => Frase correta.` | |
| `sequence` | `- linha` (na ordem certa) | exibidas embaralhadas; o gabarito mostra a ordem |
| `rewrite`, `open` | `- frase/pergunta => resposta` | `lines: N` define linhas por item |
| `sort` | `cols: A \| B` e `- palavra => A` | |
| `speak` | `- pergunta` | sem gabarito |
| `roleplay` | `- Student A: instruções` | cartões de papel |
| `write` | `- item da checklist`, `lines: N`, `model: texto` | `model:` vai para o gabarito |

Em qualquer exercício: linhas soltas viram texto de leitura (com `###` para título e `>` para diálogo) e linhas `~ Nome: fala` viram transcrição de áudio (botão "Ouvir" na tela, transcrição no gabarito).

## Como contribuir

1. Faça um fork e crie um branch.
2. Edite ou crie um arquivo em `content/lessons/` (o `id` deve ser igual ao nome do arquivo; a ordem segue o módulo e o id).
3. Rode `python build.py` e confira a aula em `docs/aulas/<id>.html`, inclusive a pré-visualização de impressão (Ctrl+P).
4. Faça commit do `.md` **e** da pasta `docs/` gerada, e abra um pull request.

Diretrizes: escreva material **original** (não copie livros ou sites), mantenha instruções em inglês com tradução em português, inclua gabarito para todo exercício fechado e use imagens apenas com licença livre (registre autor e licença em `content/images.json`). Uma ação do GitHub verifica se `docs/` está atualizado.

## Referências pedagógicas

A progressão de gramática, vocabulário e funções segue:

- Council of Europe — [CEFR Companion Volume (2020)](https://www.coe.int/en/web/common-european-framework-reference-languages) (descritores A1–B2)
- British Council & EAQUALS — [Core Inventory for General English](https://www.eaquals.org/resources/the-core-inventory-for-general-english/)
- Cambridge — [English Profile](https://www.englishprofile.org/) (English Grammar Profile / English Vocabulary Profile)
- British Council — [LearnEnglish grammar](https://learnenglish.britishcouncil.org/free-resources/grammar)
- [LINCS — OER for English Language Instruction](https://lincs.ed.gov/federal-initiatives/esl-pro/oer-for-el-instruction) e [OER Commons — Adult Education](https://oercommons.org/groups/adult-education-open-community-of-resources/45)
- Repositórios de ESL no GitHub: [LKirst/lie-esl](https://github.com/LKirst/lie-esl), [danoff/elt](https://github.com/danoff/elt)

Nenhum conteúdo dessas fontes foi copiado; elas serviram para planejar a sequência e o nível de cada aula.

## Licenças

- **Conteúdo** (`content/`, textos e exercícios em `docs/`): [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) — veja [LICENSE-CONTENT.md](LICENSE-CONTENT.md).
- **Código** (`build.py`, `static/`): [MIT](LICENSE).
- **Ilustrações da família** (`static/family/`): feitas para este projeto e retratam a nossa família. **Não** estão sob CC BY-SA: não reutilize fora deste site.
- **Imagens:** Wikimedia Commons, cada uma com autor e licença indicados na aula e em `content/images.json` (CC0, domínio público, CC BY 2.0/3.0/4.0, CC BY-SA 4.0).
