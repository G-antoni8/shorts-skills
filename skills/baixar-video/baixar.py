"""Baixa vídeos por link com o yt-dlp e anota a origem em FONTES.csv.

Uso: python baixar.py LINK [LINK...] [--nome NOME] [--pasta PASTA] [--audio] [--max 1920]
     python baixar.py --checar
"""
import argparse
import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")


def achar_ytdlp():
    if importlib.util.find_spec("yt_dlp"):
        return [sys.executable, "-m", "yt_dlp"]
    return ["yt-dlp"] if shutil.which("yt-dlp") else None


def checar():
    js = next((x for x in ("deno", "node") if shutil.which(x)), None)
    itens = [("yt-dlp", bool(achar_ytdlp()), "obrigatório"),
             ("ffmpeg", bool(shutil.which("ffmpeg")), "obrigatório"),
             ("deno ou node", bool(js), "recomendado para o YouTube")]
    for nome, tem, nota in itens:
        print(f"{'OK    ' if tem else 'FALTA '} {nome} ({nota})")
    return itens[0][1] and itens[1][1]


def baixar(link, pasta, nome, audio, maximo):
    modelo = (nome.replace("%", "%%") if nome else "%(title).60B-%(id)s") + ".%(ext)s"
    cmd = achar_ytdlp() + ["--no-warnings", "--no-playlist", "--windows-filenames", "--force-overwrites",
                           "--max-filesize", "500M", "-P", str(pasta), "-o", modelo, "--encoding", "utf-8",
                           "--no-simulate", "--print",
                           "after_move:%(.{filepath,webpage_url,uploader,upload_date,title})j"]
    if not shutil.which("deno") and shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    if audio:
        cmd += ["-x", "--audio-format", "mp3"]
    else:
        cmd += ["-f", f"bv*[height<={maximo}]+ba/b[height<={maximo}]/b", "-S", "vcodec:h264,res,acodec:aac",
                "--merge-output-format", "mp4"]
    # No áudio, se a faixa separada falhar, tenta de novo tirando o som do vídeo completo.
    for extra in ([], ["-f", "b"]) if audio else ([],):
        r = subprocess.run(cmd + extra + ["--", link], capture_output=True, text=True, encoding="utf-8", errors="replace")
        linhas = [x for x in r.stdout.splitlines() if x.startswith("{")]
        if linhas and not r.returncode:
            break
    if r.returncode or not linhas:
        erro = [x for x in r.stderr.splitlines() if "ERROR" in x]
        print(f"FALHOU  {link}\n        {(erro or ['nada baixado (pode passar de 500 MB)'])[-1][:250]}")
        return False
    d = json.loads(linhas[-1])
    arq = Path(d["filepath"])
    fontes = pasta / "FONTES.csv"
    antigas = []
    if fontes.exists():
        with open(fontes, encoding="utf-8-sig", newline="") as f:
            antigas = list(csv.reader(f, delimiter=";"))[1:]
    antigas = [x for x in antigas if x and x[0] != arq.name]
    antigas.append([arq.name, d.get("webpage_url") or link, d.get("uploader") or "", d.get("upload_date") or "",
                    (d.get("title") or "").replace("\n", " "), date.today().isoformat()])
    with open(fontes, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["arquivo", "link", "autor da postagem", "data da postagem", "título", "baixado em"])
        w.writerows(sorted(antigas))
    print(f"OK      {arq}  ({arq.stat().st_size / 1e6:.1f} MB)")
    return True


def main():
    p = argparse.ArgumentParser(description="Baixa vídeos por link com o yt-dlp.")
    p.add_argument("links", nargs="*")
    p.add_argument("--nome", help="nome do arquivo, sem extensão (com vários links: nome-01, nome-02...)")
    p.add_argument("--pasta", default="videos-baixados", help="onde salvar (padrão: videos-baixados na pasta atual)")
    p.add_argument("--audio", action="store_true", help="só o áudio, em mp3")
    p.add_argument("--max", type=int, default=1920, help="altura máxima do vídeo")
    p.add_argument("--checar", action="store_true", help="só confere se os programas estão instalados")
    a = p.parse_args()
    if a.checar:
        sys.exit(0 if checar() else 1)
    if not a.links:
        p.error("faltou o link")
    if not (achar_ytdlp() and shutil.which("ffmpeg")):
        checar()
        sys.exit("Instale o que falta (veja o SKILL.md desta pasta) e abra o terminal de novo.")
    ruins = [x for x in a.links if not re.match(r"https?://", x)]
    if ruins:
        sys.exit(f"Não é um link: {ruins[0]}")
    pasta = Path(a.pasta).expanduser().resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    nome = re.sub(r'[\\/:*?"<>|]', "-", a.nome) if a.nome else None
    ok = [baixar(x, pasta, f"{nome}-{n:02d}" if nome and len(a.links) > 1 else nome, a.audio, a.max)
          for n, x in enumerate(a.links, 1)]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
