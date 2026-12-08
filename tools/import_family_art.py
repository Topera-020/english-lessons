"""Importa as ilustrações da família para o site (WebP otimizado) e atualiza os textos alternativos.

Uso:
    python tools/import_family_art.py <pasta-de-origem>

A pasta de origem (fora do repositório) deve ter:
    ilustracoes/cenas/cena_<id-da-aula>.jpg   cenas 4:3, uma por aula
    ilustracoes/<retrato>.jpg                 retratos 1:1 (mae, pa, eu, irma, cunhado, avo, prima, cachorros, family)
    prompts_cenas.md                          tabelas "| id título | personagens | descrição da cena |"

Saída (no repositório):
    static/family/scenes/<id>.webp            cenas com ~1200 px de largura
    static/family/thumbs/<id>.webp            miniaturas 192x144 para o índice
    static/family/<papel>.webp                retratos com ~400 px (family: ~720 px)
    content/family_scenes.json                {id: texto alternativo em inglês} (só acrescenta; edite à mão à vontade)

Só converte o que é novo ou mudou; rode de novo quando chegarem cenas novas e depois `python build.py`.
Requer Pillow.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "family"
ALT_JSON = ROOT / "content" / "family_scenes.json"
MAX_BYTES = 150_000

# arquivo de origem -> nome publicado (só papéis, nunca nomes reais)
PORTRAITS = {
    "pa": "dad", "mae": "mom", "eu": "me", "irma": "sister", "cunhado": "brother-in-law",
    "avo": "grandma", "prima": "cousin", "cachorros": "dogs", "family": "family",
}


def save_webp(src: Path, dst: Path, width: int) -> int:
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    for q in (82, 76, 70, 64, 58, 52, 46):
        im.save(dst, "WEBP", quality=q, method=6)
        if dst.stat().st_size <= MAX_BYTES:
            break
    return dst.stat().st_size


def fresh(src: Path, dst: Path) -> bool:
    return dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime


def scene_alts(md: Path) -> dict[str, str]:
    alts = {}
    for line in md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*((?:st|a1|a2|b1|b2|tr|mu)-\d\d)\b[^|]*\|[^|]*\|\s*(.+?)\s*\|\s*$", line)
        if m:
            text = m.group(2).strip().rstrip(".")
            alts[m.group(1)] = "Illustration: " + text[0].upper() + text[1:] + "."
    return alts


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    lessons = {p.stem for p in (ROOT / "content" / "lessons").glob("*.md")}

    added, kept, skipped = [], 0, []
    for f in sorted((src / "ilustracoes" / "cenas").glob("cena_*.jpg")):
        lid = f.stem[len("cena_"):]
        if lid not in lessons:
            skipped.append(f.name)
            continue
        dst = OUT / "scenes" / f"{lid}.webp"
        if fresh(f, dst):
            kept += 1
            continue
        size = save_webp(f, dst, 1200)
        added.append(f"{lid} ({size // 1024} KB)")

    # miniaturas para o índice (192x144 = 96x72 em telas 2x), refeitas quando a cena muda
    thumbs = 0
    for scene in sorted((OUT / "scenes").glob("*.webp")):
        dst = OUT / "thumbs" / scene.name
        if not fresh(scene, dst):
            im = Image.open(scene).convert("RGB")
            im = im.resize((192, round(im.height * 192 / im.width)), Image.LANCZOS)
            top = max(0, (im.height - 144) // 2)
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.crop((0, top, 192, top + 144)).save(dst, "WEBP", quality=72, method=6)
            thumbs += 1

    for name, role in PORTRAITS.items():
        f = src / "ilustracoes" / f"{name}.jpg"
        dst = OUT / f"{role}.webp"
        if f.exists() and not fresh(f, dst):
            save_webp(f, dst, 720 if role == "family" else 400)

    md = src / "prompts_cenas.md"
    if md.exists():
        alts = json.loads(ALT_JSON.read_text(encoding="utf-8")) if ALT_JSON.exists() else {}
        # só acrescenta: textos já existentes (talvez editados à mão) não são sobrescritos
        alts.update({k: v for k, v in scene_alts(md).items() if k in lessons and k not in alts})
        ALT_JSON.write_text(json.dumps(dict(sorted(alts.items())), ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")

    total = len(list((OUT / "scenes").glob("*.webp")))
    print(f"cenas novas/atualizadas: {len(added)} · já existentes: {kept} · total no site: {total}"
          f" · miniaturas refeitas: {thumbs}")
    for a in added:
        print("  +", a)
    if skipped:
        print("ignoradas (aula inexistente):", ", ".join(skipped))


if __name__ == "__main__":
    main()
