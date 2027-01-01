"""Copia as skills deste repositório para a pasta de skills do Claude.

Uso: python instalar.py                 instala só a baixar-video
     python instalar.py --opcional      instala também analisar-canal e achar-fonte
     python instalar.py --atualizar     troca as que já estão instaladas (junte com --opcional se for o caso)
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description="Instala as skills no Claude Code.")
    p.add_argument("--opcional", action="store_true", help="instala também a parte opcional")
    p.add_argument("--atualizar", action="store_true", help="substitui as skills já instaladas")
    p.add_argument("--destino", default="~/.claude/skills", help="pasta de skills (padrão: ~/.claude/skills)")
    a = p.parse_args()
    destino = Path(a.destino).expanduser()
    destino.mkdir(parents=True, exist_ok=True)
    puladas = 0
    for grupo in ["skills"] + (["opcional"] if a.opcional else []):
        for origem in sorted(x for x in (AQUI / grupo).iterdir() if (x / "SKILL.md").exists()):
            alvo = destino / origem.name
            if alvo.exists() and not a.atualizar:
                print(f"JÁ EXISTE  {alvo}  (use --atualizar para substituir)")
                puladas += 1
                continue
            shutil.copytree(origem, alvo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            print(f"OK         {alvo}")
    print("Feche e abra o Claude para ele enxergar as skills.")
    sys.exit(1 if puladas else 0)


if __name__ == "__main__":
    main()
