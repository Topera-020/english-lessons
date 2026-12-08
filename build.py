#!/usr/bin/env python3
"""Gera o site estático em docs/ a partir de content/.

Uso:  python build.py          (só biblioteca padrão do Python 3.9+)

- content/modules.json  -> módulos (níveis) na ordem de exibição
- content/images.json   -> imagens livres (Wikimedia Commons) com crédito e licença
- content/lessons/*.md  -> uma aula por arquivo (formato descrito no README)
- content/sobre.md      -> página "Sobre"
- static/               -> CSS e JS copiados para docs/assets/
"""
from __future__ import annotations

import html
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
SITE_TITLE = "Aulas de Inglês para a Família"
REPO_URL = "https://github.com/Topera-020/english-lessons"

FOCUS = {
    "vocabulario": "Vocabulário",
    "gramatica": "Gramática",
    "leitura": "Leitura",
    "escuta": "Escuta",
    "escrita": "Escrita",
    "conversacao": "Conversação",
    "pronuncia": "Pronúncia",
}

EX_TYPES = {
    "gap": "Complete",
    "mc": "Múltipla escolha",
    "match": "Ligue as colunas",
    "tf": "Verdadeiro ou falso",
    "order": "Ordene as palavras",
    "rewrite": "Reescreva",
    "open": "Responda",
    "speak": "Conversação",
    "roleplay": "Role-play",
    "write": "Produção escrita",
    "sort": "Classifique",
    "sequence": "Ordene",
}

ICON_PRINT = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>'
ICON_AUDIO = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M19 5a10 10 0 0 1 0 14"/></svg>'
ICON_KEY = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>'

errors: list[str] = []


def write(path: Path, text: str) -> None:
    """Grava sempre com LF, para o build ser idêntico em Windows e Linux (CI)."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- inline / blocos
# Amostras de cor: {{color:red}} no texto vira um círculo com a cor real (tela e impressão).
COLORS = {
    "red": "#d62828", "blue": "#1f5fd1", "light blue": "#8ecae6", "dark blue": "#14286e",
    "green": "#2e9a46", "yellow": "#ffd60a", "orange": "#f77f00", "pink": "#ff8fb8",
    "purple": "#7b2cbf", "brown": "#7a4a21", "black": "#111111", "white": "#ffffff",
    "gray": "#8a8a8a", "grey": "#8a8a8a", "beige": "#e9d8b4",
}
LIGHT_COLORS = {"white", "yellow", "beige", "light blue", "pink"}
COLOR_RE = re.compile(r"\{\{colou?r:\s*([a-z][a-z ]*?)\s*\}\}")


def swatch(m: re.Match) -> str:
    name = m.group(1)
    if name not in COLORS:
        errors.append(f"cor desconhecida em {{{{color:{name}}}}}")
        return ""
    light = " swatch-light" if name in LIGHT_COLORS else ""
    return f'<span class="swatch{light}" style="background:{COLORS[name]}" role="img" aria-label="{name}" title="{name}"></span>'


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = COLOR_RE.sub(swatch, s)
    s = re.sub(r"_{3,}", '<span class="blank"></span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    s = re.sub(r"~~(.+?)~~", r"<s>\1</s>", s)
    s = re.sub(r"\[([^\]]+)\]\(aula:([a-z0-9-]+)\)", r'<a href="\2.html">\1</a>', s)  # link para outra aula
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)  # externo: nova aba
    return s


def render_table(rows: list[str]) -> str:
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    head, body = cells[0], cells[1:]
    out = ['<div class="table-wrap"><table><thead><tr>']
    out += [f"<th>{inline(c)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


PLAY_ICON = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="7 4 20 12 7 20 7 4"/></svg>')


def video_html(spec: str) -> str:
    """'@video <id do YouTube> | título' -> fachada clicável; o iframe (youtube-nocookie) só é criado no clique
    (static/lesson.js). Na impressão some; os links do vídeo e da letra ficam no texto da aula."""
    vid, _, title = (p.strip() for p in spec.partition("|"))
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) or not title:
        errors.append(f"@video inválido: '{spec}' (use: @video <id> | título)")
        return ""
    t = esc(title)
    return (f'<figure class="video no-print"><div class="video-frame" data-yt="{vid}" data-title="{t}">'
            f'<button type="button" class="video-play" aria-label="Assistir aqui: {t}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy" decoding="async">'
            f'<span class="video-btn">{PLAY_ICON}</span></button></div>'
            f'<figcaption>Clique para assistir aqui. O vídeo vem do YouTube e só é carregado quando você clica.</figcaption></figure>')


BOOK_ICON = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/></svg>')


def button_html(spec: str) -> str:
    """'@button texto | https://...' -> botão de destaque para um site externo (nova aba); na impressão vira texto + URL."""
    text, _, url = (p.strip() for p in spec.partition("|"))
    if not text or not re.fullmatch(r"https://[^\s\"'<>]+", url):
        errors.append(f"@button inválido: '{spec}' (use: @button texto | https://...)")
        return ""
    return (f'<p class="cta"><a class="btn btn-primary btn-cta" href="{esc(url)}" target="_blank" rel="noopener">'
            f'{BOOK_ICON}<span>{esc(text)}</span></a></p>')


def render_md(lines: list[str]) -> str:
    """Markdown reduzido: ## / ###, parágrafos, listas (- ), listas 'en = pt' (glossário),
    exemplos (> ), dicas (! ) e tabelas (| a | b |)."""
    out: list[str] = []
    buf: list[str] = []
    kind = None

    def flush():
        nonlocal buf, kind
        if not buf:
            kind = None
            return
        if kind == "p":
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
        elif kind == "ul":
            if all(" = " in b for b in buf):
                pairs = [b.split(" = ", 1) for b in buf]
                out.append('<dl class="vocab">' + "".join(
                    f'<div><dt lang="en">{inline(a)}</dt><dd>{inline(b)}</dd></div>' for a, b in pairs) + "</dl>")
            else:
                out.append("<ul>" + "".join(f"<li>{inline(b)}</li>" for b in buf) + "</ul>")
        elif kind == "ex":
            out.append('<div class="examples" lang="en">' + "".join(f"<p>{inline(b)}</p>" for b in buf) + "</div>")
        elif kind == "tip":
            out.append('<aside class="tip">' + "<br>".join(inline(b) for b in buf) + "</aside>")
        elif kind == "table":
            out.append(render_table(buf))
        buf, kind = [], None

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue
        if line.startswith("### "):
            flush(); out.append(f"<h3>{inline(line[4:])}</h3>"); continue
        if line.startswith("## "):
            flush(); out.append(f"<h2>{inline(line[3:])}</h2>"); continue
        if line.startswith("# "):
            flush(); out.append(f"<h1>{inline(line[2:])}</h1>"); continue
        if line.startswith("@video "):
            flush(); out.append(video_html(line[7:])); continue
        if line.startswith("@button "):
            flush(); out.append(button_html(line[8:])); continue
        for prefix, k in (("- ", "ul"), ("> ", "ex"), ("! ", "tip"), ("|", "table")):
            if line.startswith(prefix):
                if kind != k:
                    flush(); kind = k
                buf.append(line if k == "table" else line[len(prefix):].strip())
                break
        else:  # cada linha de texto é um parágrafo
            flush(); kind = "p"
            buf.append(line.strip())
            flush()
    flush()
    return "\n".join(out)


# ---------------------------------------------------------------- parsing
def parse_front(text: str, name: str):
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        errors.append(f"{name}: sem front matter")
        return {}, text
    meta: dict = {}
    key = None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if line.lstrip().startswith("- ") and key:
            if not isinstance(meta.get(key), list):
                meta[key] = []
            meta[key].append(line.strip()[2:].strip())
            continue
        k, _, v = line.partition(":")
        key = k.strip()
        meta[key] = v.strip()
    return meta, text[m.end():]


def split_answer(s: str):
    if " => " in s:
        a, b = s.rsplit(" => ", 1)
        return a.strip(), b.strip()
    if s.startswith("=> ") or s.strip() == "=>":
        return "", s.strip()[2:].strip()
    if s.endswith(" =>"):
        return s[:-3].strip(), ""
    return s.strip(), None


def parse_exercises(lines: list[str]):
    exercises = []
    cur = None
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("@ex "):
            parts = [p.strip() for p in line[4:].split("|")]
            cur = {"type": parts[0], "instr": parts[1] if len(parts) > 1 else "",
                   "pt": parts[2] if len(parts) > 2 else "", "text": [], "items": [],
                   "bank": [], "cols": [], "lines": None, "script": [], "model": []}
            exercises.append(cur)
            continue
        if cur is None:
            continue
        s = line.strip()
        if s.startswith("bank:"):
            cur["bank"] = [w.strip() for w in s[5:].split(",") if w.strip()]
        elif s.startswith("cols:"):
            cur["cols"] = [w.strip() for w in s[5:].split("|")]
        elif s.startswith("lines:"):
            cur["lines"] = int(s[6:].strip())
        elif s.startswith("model:"):
            cur["model"].append(s[6:].strip())
        elif s.startswith("~ "):
            cur["script"].append(s[2:].strip())
        elif line.startswith("- "):
            cur["items"].append(split_answer(line[2:]))
        else:
            cur["text"].append(line)
    return exercises


# ---------------------------------------------------------------- render de exercícios
def rng_for(*parts) -> random.Random:
    return random.Random("|".join(map(str, parts)))


def write_lines(n: int) -> str:
    return '<div class="write-lines">' + '<span></span>' * n + "</div>"


BLANK_RE = re.compile(r"_{3,}")


def blank_parts(ans: str, k: int, where: str):
    """Resposta de um item com k lacunas -> lista (por lacuna) de alternativas aceitas.
    Alternativas separadas por " / "; lacunas separadas por "…" (ou ";" / "," quando bate)."""
    alts = [a.strip() for a in ans.split(" / ") if a.strip()]
    per = [[] for _ in range(k)]
    for alt in alts:
        parts = [alt]
        if k > 1:
            for sep in ("…", "...", ";", ","):
                cand = [x.strip() for x in alt.split(sep)]
                if len(cand) == k:
                    parts = cand
                    break
        if len(parts) != k:
            if alt is alts[0]:
                errors.append(f"{where}: resposta '{ans}' não divide em {k} lacunas")
            continue
        for i, x in enumerate(parts):
            if x and x not in per[i]:
                per[i].append(x)
    return per


def render_items(ex, lid, idx):
    t = ex["type"]
    items = ex["items"]
    key: list[str] = []
    body: list[str] = []

    if t == "match":
        lefts, rights = [], []
        for text, _ in items:
            if " == " not in text:
                errors.append(f"{lid} ex{idx}: item de match sem ' == ': {text}")
                continue
            a, b = text.split(" == ", 1)
            lefts.append(a.strip()); rights.append(b.strip())
        order = list(range(len(rights)))
        r = rng_for(lid, idx)
        for _ in range(10):
            r.shuffle(order)
            if all(order[i] != i for i in range(len(order))) or len(order) < 2:
                break
        letters = "abcdefghijklmnopqrstuvwxyz"
        pos = {orig: k for k, orig in enumerate(order)}
        body.append('<div class="match" lang="en"><ol class="match-left">' +
                    "".join(f"<li>{inline(a)} <span class=\"match-box\"></span></li>" for a in lefts) +
                    '</ol><ol class="match-right" type="a">' +
                    "".join(f"<li>{inline(rights[o])}</li>" for o in order) + "</ol></div>")
        key.append("<p>" + " · ".join(f"{i + 1}–{letters[pos[i]]}" for i in range(len(lefts))) + "</p>")
        ex["check"] = {"answers": [letters[pos[i]] for i in range(len(lefts))], "n": len(rights)}
        return body, key

    if t == "sort":
        cols = ex["cols"]
        words = [w for w, _ in items]
        shuffled = words[:]
        rng_for(lid, idx).shuffle(shuffled)
        body.append('<p class="bank" lang="en">' + " · ".join(inline(w) for w in shuffled) + "</p>")
        per = {c: [w for w, a in items if (a or "").strip() == c] for c in cols}
        for w, a in items:
            if (a or "").strip() not in per:
                errors.append(f"{lid} ex{idx}: '{w}' com coluna desconhecida '{a}'")
        rows = max((len(v) for v in per.values()), default=1) + 1
        body.append('<div class="table-wrap"><table class="sort-table" lang="en"><thead><tr>' +
                    "".join(f"<th>{inline(c)}</th>" for c in cols) + "</tr></thead><tbody>" +
                    ("<tr>" + "<td></td>" * len(cols) + "</tr>") * rows + "</tbody></table></div>")
        key.append("<ul>" + "".join(f"<li><strong>{inline(c)}:</strong> {inline(', '.join(v))}</li>" for c, v in per.items()) + "</ul>")
        col_of = {w: (a or "").strip() for w, a in items}
        ex["check"] = {"cols": cols, "words": [[w, col_of[w]] for w in shuffled]}
        return body, key

    if t == "sequence":  # itens escritos na ordem certa; exibidos embaralhados
        texts = [x for x, _ in items]
        order = list(range(len(texts)))
        r = rng_for(lid, idx)
        for _ in range(10):
            r.shuffle(order)
            if sum(order[i] == i for i in range(len(order))) <= 1:
                break
        letters = "abcdefghijklmnopqrstuvwxyz"
        pos = {orig: k for k, orig in enumerate(order)}
        body.append('<ol class="items items-sequence" type="a" lang="en">' + "".join(
            f'<li><span class="match-box"></span> {inline(texts[o])}</li>' for o in order) + "</ol>")
        key.append("<p>" + " → ".join(letters[pos[i]] for i in range(len(texts))) + "</p>")
        ex["check"] = {"answers": [o + 1 for o in order]}
        return body, key

    if t == "roleplay":
        cards = []
        for text, _ in items:
            role, _, desc = text.partition(":")
            cards.append(f'<div class="role-card"><h4>{inline(role.strip())}</h4><p>{inline(desc.strip())}</p></div>')
        body.append('<div class="role-cards" lang="en">' + "".join(cards) + "</div>")
        return body, key

    if t == "speak":
        body.append('<ul class="prompts" lang="en">' + "".join(f"<li>{inline(x)}</li>" for x, _ in items) + "</ul>")
        return body, key

    if t == "write":
        if items:
            body.append('<ul class="checklist" lang="en">' + "".join(f"<li>{inline(x)}</li>" for x, _ in items) + "</ul>")
        body.append(write_lines(ex["lines"] or 10))
        ex["check"] = {"model": " ".join(ex["model"])}
        return body, key

    lis = []
    answers = []
    check: list = []
    where = f"{lid} ex{idx}"
    reading_blanks = sum(len(BLANK_RE.findall(l)) for l in ex["text"])
    key_only = [a for x, a in items if not x]
    if t == "gap" and key_only and len(key_only) != reading_blanks:
        errors.append(f"{where}: {reading_blanks} lacunas no texto e {len(key_only)} respostas")
    for text, ans in items:
        if not text:  # item só de gabarito (lacunas numeradas no texto)
            answers.append(ans or "")
            if t == "gap":
                check.append(blank_parts(ans or "", 1, where)[0])
            continue
        if t == "gap":
            k = len(BLANK_RE.findall(text))
            if k == 0:
                errors.append(f"{where}: item de lacuna sem ___: {text}")
            else:
                check.extend(blank_parts(ans or "", k, where))
        if t == "mc":
            m = re.search(r"\[([^\]]+\|[^\]]+)\]", text)
            if not m:
                errors.append(f"{lid} ex{idx}: múltipla escolha sem [a | b]: {text}")
                opts_html, stem = "", text
            else:
                opts = [o.strip() for o in m.group(1).split("|")]
                if ans and ans not in opts:
                    errors.append(f"{lid} ex{idx}: resposta '{ans}' não está nas opções {opts}")
                stem = text[:m.start()].rstrip() + (" ___ " if m.end() < len(text) else "") + text[m.end():].lstrip()
                if m.end() >= len(text):
                    stem = text[:m.start()].rstrip()
                opts_html = '<span class="opts">' + "".join(
                    f'<span class="opt"><span class="circle">{"abcdefgh"[i]}</span>{inline(o)}</span>' for i, o in enumerate(opts)) + "</span>"
                check.append(opts.index(ans) if ans in opts else None)
                if ans:
                    ans = f"{'abcdefgh'[opts.index(ans)]}) {ans}" if ans in opts else ans
            lis.append(f"<li>{inline(stem)} {opts_html}</li>")
        elif t == "tf":
            tf = (ans or "").strip()
            if tf[:1] not in ("T", "F"):
                errors.append(f"{where}: V/F sem T ou F: {text}")
            check.append([tf[:1], tf[1:].strip().strip("()").strip()])
            lis.append(f'<li><span class="tf-text">{inline(text)}</span><span class="tf"><span>T</span><span>F</span></span></li>')
        elif t == "order":
            check.append(ans or "")
            lis.append(f'<li><span class="scramble" lang="en">{inline(text)}</span>{write_lines(1)}</li>')
        elif t in ("rewrite", "open"):
            check.append(ans or "")
            lis.append(f"<li>{inline(text)}{write_lines(ex['lines'] or 1)}</li>")
        else:  # gap e genérico
            lis.append(f"<li>{inline(text)}</li>")
        answers.append(ans if ans is not None else "")
    if t in ("mc", "tf", "gap", "order", "rewrite", "open"):
        ex["check"] = {"answers": check}
        if t == "open":
            ex["check"]["model"] = " ".join(ex["model"])
    if lis:
        cls = "items items-" + t
        body.append(f'<ol class="{cls}" lang="en">' + "".join(lis) + "</ol>")
    if any(answers):
        key.append('<ol class="key-list" lang="en">' + "".join(f"<li>{inline(a) if a else '<em>resposta pessoal</em>'}</li>" for a in answers) + "</ol>")
    elif t == "open":
        key.append("<p><em>Respostas pessoais.</em></p>")
    return body, key


def render_exercise(ex, lid, idx):
    t = ex["type"]
    if t not in EX_TYPES:
        errors.append(f"{lid}: tipo de exercício desconhecido '{t}'")
    parts = [f'<section class="exercise ex-{t}" id="ex{idx}">',
             f'<div class="ex-head"><span class="ex-num">{idx}</span><div><span class="ex-type">{EX_TYPES.get(t, t)}</span>'
             f'<p class="instr" lang="en">{inline(ex["instr"])}</p>' +
             (f'<p class="instr-pt">{inline(ex["pt"])}</p>' if ex["pt"] else "") + "</div></div>"]
    if ex["script"]:
        data = esc(json.dumps(ex["script"], ensure_ascii=False))
        parts.append(f'<div class="listen no-print"><button type="button" class="btn btn-listen" data-script="{data}">{ICON_AUDIO}<span>Ouvir o áudio</span></button>'
                     '<span class="listen-hint">Voz sintetizada do navegador. Em sala, o professor pode ler a transcrição do gabarito.</span></div>')
        parts.append('<p class="print-only listen-print">Escute o áudio (o professor lê a transcrição do gabarito).</p>')
    if ex["bank"]:
        parts.append('<p class="bank" lang="en">' + " · ".join(inline(w) for w in ex["bank"]) + "</p>")
    if any(l.strip() for l in ex["text"]):
        parts.append('<div class="reading" lang="en">' + render_md(ex["text"]) + "</div>")
    body, key = render_items(ex, lid, idx)
    if ex.get("check"):
        parts[0] = parts[0][:-1] + f' data-check="{esc(json.dumps(ex["check"], ensure_ascii=False))}">'
    parts += body
    parts.append("</section>")

    key_html = ""
    if ex["model"]:
        key.append('<div class="model"><strong>Modelo de resposta:</strong> <span lang="en">' + " ".join(inline(m) for m in ex["model"]) + "</span></div>")
    if t in ("speak", "roleplay") and not key:
        key.append("<p><em>Atividade oral — sem gabarito. Observe fluência, vocabulário da aula e pronúncia.</em></p>")
    if t == "write" and not ex["model"]:
        key.append("<p><em>Resposta pessoal. Verifique os itens da lista e a estrutura estudada.</em></p>")
    if ex["script"]:
        key.append('<div class="transcript"><strong>Transcrição:</strong>' +
                   "".join(f'<p lang="en">{inline(s)}</p>' for s in ex["script"]) + "</div>")
    key_html = f'<div class="key-ex"><h3>Exercício {idx} <small>{EX_TYPES.get(t, t)}</small></h3>{"".join(key)}</div>'
    return "\n".join(parts), key_html


# ---------------------------------------------------------------- páginas
def layout(title: str, body: str, depth: int, desc: str = "", body_class: str = "") -> str:
    root = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:ital,wght@0,400;0,600;0,700;0,800;1,400&display=swap">
<meta name="theme-color" content="#c0532f">
<link rel="stylesheet" href="{root}assets/style.css">
<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">
</head>
<body class="{body_class}">
<header class="site-nav no-print">
  <a class="brand" href="{root}index.html"><span class="brand-mark" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M12 17.5s-3.2-1.9-3.2-4a1.7 1.7 0 0 1 3.2-.8 1.7 1.7 0 0 1 3.2.8c0 2.1-3.2 4-3.2 4z"/></svg></span>{SITE_TITLE}</a>
  <nav><a href="{root}index.html">Aulas</a><a href="{root}sobre.html">Sobre</a><a href="{REPO_URL}">GitHub</a></nav>
</header>
{body}
<footer class="site-footer no-print">
  <p class="footer-love">Feito com carinho para a nossa família.</p>
  <p>Conteúdo sob <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.pt_BR">CC BY-SA 4.0</a> · código sob licença MIT · imagens com a licença indicada em cada aula.
  <a href="{root}sobre.html">Referências e créditos</a>.</p>
</footer>
</body>
</html>
"""


def mod_badge(m) -> str:
    """Rótulo curto do módulo (nível ou 'badge' próprio, p.ex. módulos temáticos)."""
    return m.get("badge") or m["level"]


LEVEL_ORDER = ["Pre-A1", "A1", "A2", "B1", "B2", "C1", "C2"]


def badges(focus: list[str]) -> str:
    return "".join(f'<span class="badge f-{f}">{FOCUS[f]}</span>' for f in focus)


FAMILY_DIR = ROOT / "static" / "family"
FAMILY = [  # (arquivo, papel, frase em inglês, tradução) — só papéis, sem nomes reais
    ("dad", "Dad", "Dad is an electrical engineer. He loves good food and has a small koi pond in the backyard.",
     "O pai é engenheiro eletricista. Ama comer bem e tem um laguinho de carpas no quintal."),
    ("mom", "Mom", "Mom handles the finances of the family business.",
     "A mãe cuida do financeiro da empresa da família."),
    ("me", "Me", "I'm an engineer and a programmer. I work from home and I collect trading cards.",
     "Sou engenheiro e programador. Trabalho de casa e coleciono cartas colecionáveis."),
    ("sister", "My sister", "My sister loves traveling. She has been to Africa, the USA and Mexico.",
     "Minha irmã ama viajar. Já foi à África, aos EUA e ao México."),
    ("brother-in-law", "My brother-in-law", "My brother-in-law is a rock guitarist.",
     "Meu cunhado é guitarrista de rock."),
    ("dogs", "The dogs", "My sister and brother-in-law have two dogs: a Blue Heeler and a Belgian Malinois.",
     "Minha irmã e meu cunhado têm dois cachorros: um Blue Heeler e um Pastor Belga Malinois."),
    ("grandma", "Grandma", "Grandma is a great cook.", "A vó é uma cozinheira de mão cheia."),
    ("cousin", "My cousin", "My cousin is going to Orlando with Mom and Dad.",
     "Minha prima vai para Orlando com o pai e a mãe."),
]


def webp_size(path: Path) -> tuple[int, int]:
    """Largura/altura de um WebP lendo só o cabeçalho (o build usa só a biblioteca padrão)."""
    d = path.read_bytes()[:40]
    kind = d[12:16]
    if kind == b"VP8X":
        return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
    if kind == b"VP8L":
        b = int.from_bytes(d[21:25], "little")
        return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
    if kind == b"VP8 ":
        return int.from_bytes(d[26:28], "little") & 0x3FFF, int.from_bytes(d[28:30], "little") & 0x3FFF
    return 1200, 900


def scene_html(L, alts) -> str:
    """Cena ilustrada da aula, se existir (static/family/scenes/<id>.webp)."""
    f = FAMILY_DIR / "scenes" / f"{L['id']}.webp"
    if not f.exists():
        return ""
    w, h = webp_size(f)
    alt = alts.get(L["id"]) or f"Illustration for the lesson: {L['title']}"
    return (f'<figure class="scene"><img src="../assets/family/scenes/{L["id"]}.webp" width="{w}" height="{h}" '
            f'alt="{esc(alt)}" lang="en" decoding="async"></figure>')


def card_thumb(L) -> str:
    """Miniatura da cena no cartão do índice (static/family/thumbs/<id>.webp, gerada pelo importador)."""
    if not (FAMILY_DIR / "thumbs" / f"{L['id']}.webp").exists():
        return ""
    return (f'<img class="card-thumb" src="assets/family/thumbs/{L["id"]}.webp" width="96" height="72" '
            f'alt="" loading="lazy" decoding="async">')


def render_lesson(L, modules, images, prev, nxt, alts=None):
    lid = L["id"]
    mod = modules[L["module"]]
    exercises_html, keys_html = [], []
    for i, ex in enumerate(L["exercises"], 1):
        h, k = render_exercise(ex, lid, i)
        exercises_html.append(h); keys_html.append(k)

    fig = ""
    img = images.get(L.get("image") or "")
    if L.get("image") and not img:
        errors.append(f"{lid}: imagem '{L['image']}' não está em images.json")
    scene = scene_html(L, alts or {})
    if img and not scene:  # a cena da família substitui a foto genérica
        fig = (f'<figure class="lesson-img"><img src="{esc(img["src"])}" alt="{esc(L.get("image_alt") or img.get("alt", ""))}" loading="lazy">'
               f'<figcaption>Foto: {esc(img["author"] or "autor desconhecido")} · <a href="{esc(img["license_url"] or img["page"])}">{esc(img["license"])}</a> · '
               f'<a href="{esc(img["page"])}">Wikimedia Commons</a></figcaption></figure>')

    nav = '<div class="toolbar no-print">' \
          f'<a class="btn btn-ghost" href="../index.html#{mod["id"]}">← Índice</a>' + \
          (f'<a class="btn btn-ghost" href="{prev["id"]}.html" title="{esc(prev["title"])}">‹ Anterior</a>' if prev else "") + \
          (f'<a class="btn btn-ghost" href="{nxt["id"]}.html" title="{esc(nxt["title"])}">Próxima ›</a>' if nxt else "") + \
          '<span class="spacer"></span>' \
          f'<button type="button" class="btn btn-ghost" id="btnKey" aria-pressed="false">{ICON_KEY}<span>Mostrar gabarito</span></button>' \
          '<label class="chk"><input type="checkbox" id="printKey" checked> Imprimir com gabarito</label>' \
          f'<button type="button" class="btn btn-primary" id="btnPrint">{ICON_PRINT}<span>Imprimir</span></button>' \
          '</div>'

    objectives = "".join(f"<li>{inline(o)}</li>" for o in L["objectives"])
    topics = ", ".join(L["topics"])
    body = f"""
<main class="page lesson" data-lesson="{lid}">
{nav}
<article class="sheet">
<header class="lesson-head">
  <p class="kicker">Módulo {esc(mod_badge(mod))} · {esc(mod['title'])} · Aula {esc(L['num'])}</p>
  <h1 lang="en">{inline(L['title'])}</h1>
  <p class="subtitle">{inline(L.get('title_pt', ''))}</p>
  <dl class="meta">
    <div><dt>Nível</dt><dd><span class="level level-{L['level'].lower()}">{esc(L['level'])}</span></dd></div>
    <div><dt>Duração</dt><dd>{esc(L['duration'])}</dd></div>
    <div><dt>Assunto</dt><dd>{esc(topics)}</dd></div>
    <div class="meta-focus"><dt>Foco</dt><dd>{badges(L['focus'])}</dd></div>
  </dl>
  <div class="student"><span>Nome:</span><span class="fill"></span><span>Data:</span><span class="fill fill-short"></span></div>
  {scene}
  <div class="head-grid">
    <section class="objectives"><h2>Objetivos</h2><ul>{objectives}</ul></section>
    {fig}
  </div>
</header>
<section class="explanation">
{render_md(L['explanation'])}
</section>
<h2 class="section-title">Exercícios</h2>
{''.join(exercises_html)}
<section class="answer-key" id="gabarito">
  <h2>Gabarito <small><span lang="en">{inline(L['title'])}</span> · {esc(L['level'])} · Aula {esc(L['num'])}</small></h2>
  {''.join(keys_html)}
</section>
</article>
</main>
<script src="../assets/lesson.js" defer></script>
<script src="../assets/exercises.js" defer></script>
"""
    desc = f"Aula de inglês {L['level']} ({', '.join(FOCUS[f] for f in L['focus'])}): {L['title']} — {L.get('title_pt', '')}. Pronta para imprimir, com exercícios e gabarito."
    return layout(f"{L['title']} · {L['level']} · {SITE_TITLE}", body, 1, desc)


def render_index(lessons, modules):
    topic_count: dict[str, int] = {}
    for L in lessons:
        for t in L["topics"]:
            topic_count[t] = topic_count.get(t, 0) + 1
    topics_sorted = sorted(topic_count, key=lambda s: s.lower())

    levels = sorted({L["level"] for L in lessons}, key=lambda v: LEVEL_ORDER.index(v) if v in LEVEL_ORDER else 99)
    level_btns = "".join(f'<button type="button" class="chip" data-level="{esc(v)}" aria-pressed="false">{esc(v)}</button>' for v in levels)
    module_btns = "".join(
        f'<button type="button" class="chip chip-module{" chip-special" if m.get("special") else ""}" data-module="{esc(m["id"])}" aria-pressed="false">'
        f'{esc(mod_badge(m))} · {esc(m["title"])}</button>' for m in modules.values() if any(L["module"] == m["id"] for L in lessons))
    focus_btns = "".join(f'<button type="button" class="chip f-{k}" data-focus="{k}" aria-pressed="false">{v}</button>' for k, v in FOCUS.items())
    topic_opts = "".join(f'<option value="{esc(t)}">{esc(t)} ({topic_count[t]})</option>' for t in topics_sorted)

    sections = []
    for m in modules.values():
        ls = [L for L in lessons if L["module"] == m["id"]]
        if not ls:
            continue
        cards = []
        for L in ls:
            search = " ".join([L["title"], L.get("title_pt", ""), " ".join(L["topics"]), " ".join(L["objectives"])]).lower()
            cards.append(
                f'<li class="card" data-module="{esc(L["module"])}" data-level="{esc(L["level"])}" data-focus="{" ".join(L["focus"])}" '
                f'data-topics="{esc("|".join(L["topics"]))}" data-search="{esc(search)}">'
                f'<a href="aulas/{L["id"]}.html"><span class="card-head"><span class="card-head-text">'
                f'<span class="card-num">Aula {esc(L["num"])} · {esc(L["level"])}</span>'
                f'<span class="card-title" lang="en">{inline(L["title"])}</span></span>{card_thumb(L)}</span>'
                f'<span class="card-sub">{inline(L.get("title_pt", ""))}</span>'
                f'<span class="card-topics">{esc(" · ".join(L["topics"]))} · {esc(L["duration"])}</span>'
                f'<span class="card-badges">{badges(L["focus"])}</span></a></li>')
        sections.append(
            f'<section class="module{" module-special" if m.get("special") else ""}" id="{m["id"]}" data-module="{esc(m["id"])}">'
            f'<div class="module-head"><span class="level level-{esc(m["id"])}">{esc(mod_badge(m))}</span>'
            f'<div><h2>{esc(m["title"])}</h2><p>{inline(m["description"])}</p></div></div>'
            f'<ul class="cards">{"".join(cards)}</ul></section>')

    topic_links = "".join(f'<a class="topic" href="?assunto={esc(t)}" data-topic="{esc(t)}">{esc(t)} <small>{topic_count[t]}</small></a>' for t in topics_sorted)
    mod_links = "".join(f'<a href="#{m["id"]}"{" class=\"special\"" if m.get("special") else ""}><b>{esc(mod_badge(m))}</b> {esc(m["title"])}</a>' for m in modules.values())
    body = f"""
<main class="page home">
<section class="hero{" hero-family" if (FAMILY_DIR / "family.webp").exists() else ""}">
  {'<img class="hero-img" src="assets/family/family.webp" width="720" height="720" alt="Illustration: Dad, my sister, me and Mom hugging and smiling." lang="en">' if (FAMILY_DIR / "family.webp").exists() else ""}
  <div class="hero-text">
  <h1>{SITE_TITLE}</h1>
  <p>{len(lessons)} aulas originais e gratuitas, do <strong>zero ao B2</strong> (Quadro Europeu Comum de Referência), feitas para a nossa família — e abertas a quem quiser aprender — incluindo o módulo <a href="?modulo=starter"><strong>Inglês do zero</strong></a> para quem está começando, o módulo especial <a href="?modulo=travel"><strong>Travel English</strong></a> para quem vai viajar e o módulo <a href="?modulo=music"><strong>Music</strong></a>, para aprender com músicas do U2, de Elvis Costello e clássicos da disco.
  Cada aula traz explicação com exemplos, exercícios variados e gabarito — pronta para <strong>imprimir em A4</strong> ou usar na tela.</p>
  <nav class="module-links" aria-label="Módulos">{mod_links}</nav>
  </div>
</section>
{meet_family()}
<section class="filters no-print" aria-label="Filtros">
  <div class="filter-row"><span class="filter-label">Módulo</span>{module_btns}</div>
  <div class="filter-row"><span class="filter-label">Nível</span>{level_btns}</div>
  <div class="filter-row"><span class="filter-label">Foco</span>{focus_btns}</div>
  <div class="filter-row">
    <label class="filter-label" for="fTopic">Assunto</label>
    <select id="fTopic"><option value="">Todos os assuntos</option>{topic_opts}</select>
    <label class="sr-only" for="fSearch">Buscar</label>
    <input id="fSearch" type="search" placeholder="Buscar aula (ex.: past simple, hotel, saúde)">
    <button type="button" class="btn btn-ghost" id="fClear">Limpar</button>
  </div>
  <p class="filter-count" id="fCount" aria-live="polite"></p>
</section>
{''.join(sections)}
<p class="empty" id="fEmpty" hidden>Nenhuma aula encontrada com esses filtros.</p>
<section class="topics no-print"><h2>Assuntos</h2><div class="topic-cloud">{topic_links}</div></section>
</main>
<script src="assets/index.js" defer></script>
"""
    return layout(SITE_TITLE, body, 0, f"{len(lessons)} aulas de inglês para a família, do básico ao B2, prontas para imprimir, com exercícios e gabarito.")


def meet_family() -> str:
    cards = []
    for key, role, en, pt in FAMILY:
        f = FAMILY_DIR / f"{key}.webp"
        if not f.exists():
            continue
        w, h = webp_size(f)
        cards.append(f'<li class="person"><img src="assets/family/{key}.webp" width="{w}" height="{h}" alt="{esc(role)}" loading="lazy">'
                     f'<div><h3 lang="en">{esc(role)}</h3><p lang="en">{esc(en)}</p><p class="person-pt">{esc(pt)}</p></div></li>')
    if not cards:
        return ""
    return ('<section class="meet-family no-print" aria-labelledby="meet"><h2 id="meet" lang="en">Meet the family</h2>'
            '<p class="meet-sub">Conheça a família — os personagens das aulas.</p>'
            f'<ul class="people">{"".join(cards)}</ul></section>')


def render_about(md_text: str, n: int):
    body = f'<main class="page about"><article class="sheet prose">{render_md(md_text.replace("{{N}}", str(n)).splitlines())}</article></main>'
    return layout(f"Sobre · {SITE_TITLE}", body, 0, "Sobre o projeto, referências pedagógicas, licenças e créditos.")


# ---------------------------------------------------------------- main
def load_lessons(modules):
    lessons = []
    for path in sorted((CONTENT / "lessons").glob("*.md")):
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        meta, body = parse_front(text, path.name)
        lines = body.split("\n")
        first_ex = next((i for i, l in enumerate(lines) if l.startswith("@ex ")), len(lines))
        L = {
            "id": meta.get("id") or path.stem,
            "title": meta.get("title", ""),
            "title_pt": meta.get("title_pt", ""),
            "level": meta.get("level", ""),
            "module": meta.get("module", ""),
            "topics": [t.strip() for t in meta.get("topics", "").split(";") if t.strip()],
            "focus": [f.strip() for f in meta.get("focus", "").split(",") if f.strip()],
            "duration": meta.get("duration", "60 min"),
            "objectives": meta.get("objectives") or [],
            "image": meta.get("image", ""),
            "image_alt": meta.get("image_alt", ""),
            "explanation": lines[:first_ex],
            "exercises": parse_exercises(lines[first_ex:]),
        }
        lid = L["id"]
        if L["id"] != path.stem:
            errors.append(f"{path.name}: id '{lid}' difere do nome do arquivo")
        for f in L["focus"]:
            if f not in FOCUS:
                errors.append(f"{lid}: foco desconhecido '{f}'")
        if L["module"] not in modules:
            errors.append(f"{lid}: módulo desconhecido '{L['module']}'")
        if not L["title"] or not L["objectives"] or not L["topics"]:
            errors.append(f"{lid}: faltam title/objectives/topics")
        if len(L["exercises"]) < 4:
            errors.append(f"{lid}: só {len(L['exercises'])} exercícios (mínimo 4)")
        L["focus"] = [f for f in L["focus"] if f in FOCUS]
        lessons.append(L)
    order = list(modules)
    lessons.sort(key=lambda L: (order.index(L["module"]) if L["module"] in order else 99, L["id"]))
    for i, L in enumerate(lessons, 1):
        L["num"] = f"{i:02d}"
    return lessons


def main():
    modules = {m["id"]: m for m in json.loads((CONTENT / "modules.json").read_text(encoding="utf-8"))}
    images = json.loads((CONTENT / "images.json").read_text(encoding="utf-8"))
    alts_file = CONTENT / "family_scenes.json"
    alts = json.loads(alts_file.read_text(encoding="utf-8")) if alts_file.exists() else {}
    lessons = load_lessons(modules)
    ids = {L["id"] for L in lessons}
    for p in sorted((CONTENT / "lessons").glob("*.md")):
        for ref in re.findall(r"\]\(aula:([a-z0-9-]+)\)", p.read_text(encoding="utf-8")):
            if ref not in ids:
                errors.append(f"{p.stem}: link para aula inexistente '{ref}'")

    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():  # limpa o conteúdo (mantém a pasta, útil com servidor local aberto nela)
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    (OUT / "aulas").mkdir()
    shutil.copytree(ROOT / "static", OUT / "assets")
    write(OUT / ".nojekyll", "")

    for i, L in enumerate(lessons):
        prev = lessons[i - 1] if i > 0 else None
        nxt = lessons[i + 1] if i + 1 < len(lessons) else None
        write(OUT / "aulas" / f"{L['id']}.html", render_lesson(L, modules, images, prev, nxt, alts))
    write(OUT / "index.html", render_index(lessons, modules))
    write(OUT / "sobre.html", render_about((CONTENT / "sobre.md").read_text(encoding="utf-8"), len(lessons)))
    catalog = [{k: L[k] for k in ("id", "num", "title", "title_pt", "level", "module", "topics", "focus", "duration")} for L in lessons]
    write(OUT / "lessons.json", json.dumps(catalog, ensure_ascii=False, indent=1))

    n_ex = sum(len(L["exercises"]) for L in lessons)
    n_scenes = sum((FAMILY_DIR / "scenes" / f"{L['id']}.webp").exists() for L in lessons)
    print(f"{len(lessons)} aulas, {n_ex} exercícios, {n_scenes} cenas ilustradas -> {OUT}")
    if errors:
        print("\nProblemas encontrados:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
