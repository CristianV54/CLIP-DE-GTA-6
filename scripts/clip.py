#!/usr/bin/env python3
"""Clipper do GTA 6: transforma lives longas em cortes verticais prontos pra postar.

Comandos (depois do instalar, use o atalho ~/clipper-gta6/clip no lugar de "clip.py"):
  clip instalar                       confere e instala tudo que falta (também atualiza)
  clip buscar [--quantas 7]           acha as maiores lives de GTA 6 de hoje que já acabaram
  clip preparar LINK [LINK…]          baixa o áudio, escuta e separa os trechos mais quentes (candidatos.txt)
  clip escolher LIVE [--manter 3]     junta os momentos que a IA escreveu e fica com os melhores
  clip folhas LIVE [--a-cada 30]      folhas de contato: a live vista de cima, com o horário em cada quadro
  clip fazer LIVE                     monta os cortes em cortes/CRIADOR/LIVE/NOME DO CORTE.mp4
  clip registrar LIVE --para DIR      copia o registro (momentos, escolhidos, legendas) pra DIR/CRIADOR/LIVE
  clip automatico LINK [--quantos 3]  tudo sozinho, sem a IA ler (títulos mais simples)
  clip status                         mostra em que passo cada live está

Os passos demorados rodam em segundo plano: se aparecer AINDA TRABALHANDO, é só rodar o mesmo comando de novo.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from comum import CASA, CORTES, MODELOS, TRABALHO, YUNET, YUNET_URL, ffmpeg_embutido, hms, ler_json, pasta_da_live, tem  # noqa: E402

VENV = CASA / "ambiente"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PACOTES = ["faster-whisper", "opencv-python-headless", "numpy", "yt-dlp[default]", "certifi", "static-ffmpeg", "deno"]


def no_ambiente():
    """Roda sempre com o Python do próprio clipper, que o instalar cria."""
    if VENV_PY.exists() and Path(sys.prefix).resolve() != VENV.resolve() and sys.argv[1:2] != ["instalar"]:
        os.execv(str(VENV_PY), [str(VENV_PY), __file__, *sys.argv[1:]])


def instalar(_):
    print("Conferindo o que o computador precisa…\n")
    falta = []
    if sys.version_info < (3, 10):
        falta.append("python")
        print(f"  ✗ Python {sys.version.split()[0]} é antigo. Precisa do 3.10 ou mais novo.")
        if os.name == "nt":
            print("      Instale com:  winget install -e --id Python.Python.3.12 --scope user"
                  "   (depois feche e abra o terminal)")
        else:
            print("      Baixe o instalador oficial em https://www.python.org/downloads/ e abra o arquivo.")
    else:
        print(f"  ✓ Python {sys.version.split()[0]}")
    if "python" not in falta:
        if VENV_PY.exists():
            # ambiente criado com outro Python (ex.: um 3.15 sem pacotes prontos): apaga e refaz com o Python certo
            r = subprocess.run([str(VENV_PY), "-c", "import sys;print('%d.%d' % sys.version_info[:2])"],
                               capture_output=True, text=True)
            if r.stdout.strip() != "%d.%d" % sys.version_info[:2]:
                print("  … refazendo o ambiente do clipper com o Python", sys.version.split()[0])
                shutil.rmtree(VENV, ignore_errors=True)
        if not VENV_PY.exists():
            print("  … criando o ambiente do clipper em", VENV)
            subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
        print("  … instalando pacotes:", ", ".join(PACOTES))
        subprocess.run([str(VENV_PY), "-m", "pip", "install", "-q", "--upgrade", "pip"], check=True)
        subprocess.run([str(VENV_PY), "-m", "pip", "install", "-q", "--upgrade", *PACOTES], check=True)
        print("  ✓ pacotes do Python")
        if tem("ffmpeg") and tem("ffprobe"):
            print("  ✓ ffmpeg")
        else:
            print("  … baixando o ffmpeg (programa que monta os vídeos, uma vez só)")
            r = subprocess.run([str(VENV_PY), "-c", "import sys,static_ffmpeg,shutil;static_ffmpeg.add_paths();"
                                "sys.exit(0 if shutil.which('ffmpeg') and shutil.which('ffprobe') else 1)"])
            if r.returncode == 0:
                print("  ✓ ffmpeg")
            else:
                falta.append("ffmpeg")
                print("  ✗ não consegui baixar o ffmpeg. Confira a internet e rode 'clip.py instalar' de novo.")
    if not YUNET.exists():
        print("  … baixando o detector de rosto (OpenCV YuNet, 0,2 MB)")
        MODELOS.mkdir(parents=True, exist_ok=True)
        if tem("curl"):  # Mac e Windows 10+ já vêm com curl (o Python do python.org às vezes não acha os certificados)
            subprocess.run(["curl", "-fsSL", "-o", str(YUNET), YUNET_URL], check=True)
        else:
            subprocess.run([str(VENV_PY), "-c", "import sys,ssl,certifi,urllib.request as u;"
                            "c=ssl.create_default_context(cafile=certifi.where());"
                            "open(sys.argv[2],'wb').write(u.urlopen(sys.argv[1],context=c).read())",
                            YUNET_URL, str(YUNET)], check=True)
    print("  ✓ detector de rosto")
    if "python" not in falta:
        print("  … baixando os modelos de escuta (base e small, uma vez só)")
        subprocess.run([str(VENV_PY), "-c", "from faster_whisper import WhisperModel as W; W('base'); W('small')"],
                       check=True)
        print("  ✓ modelos de escuta")
    for p in (TRABALHO, CORTES):
        p.mkdir(parents=True, exist_ok=True)
    if falta:
        print("\nFALTA:", ", ".join(falta), "— instale e rode 'clip.py instalar' de novo.")
        sys.exit(1)
    atalhos()
    print(f"\nTUDO PRONTO. Os cortes vão sair em {CORTES}")


def atalhos():
    """Cria o atalho ~/clipper-gta6/clip (e clip.cmd no Windows): a IA não precisa achar Python nem pasta."""
    script = Path(__file__).resolve()
    sh = CASA / "clip"
    sh.write_text(f'#!/bin/sh\nexec "{VENV_PY.as_posix()}" "{script.as_posix()}" "$@"\n', encoding="utf-8")
    try:
        sh.chmod(0o755)
    except OSError:
        pass
    if os.name == "nt":
        (CASA / "clip.cmd").write_text(f'@"{VENV_PY}" "{script}" %*\r\n', encoding="utf-8")
    print(f"  ✓ atalho: {sh}" + (f"  (PowerShell: {CASA / 'clip.cmd'})" if os.name == "nt" else ""))


GTA6 = __import__("re").compile(r"gta\s*-?\s*(6|vi)(?![0-9a-z])", 2)
GTA5 = __import__("re").compile(r"gta\s*-?\s*(5|v|iv|4|rp)(?![0-9a-z])", 2)


def buscar(a):
    import json
    from comum import ytdlp
    # filtros oficiais da busca do YouTube: "Hoje" + "Mais de 20 minutos"
    filtro = "EgQIAhgC"
    vistos = {}
    for termo in a.termos:
        url = f"https://www.youtube.com/results?search_query={termo.replace(' ', '+')}&sp={filtro}"
        r = subprocess.run(ytdlp() + ["--flat-playlist", "-J", "--playlist-end", "40", "--no-warnings", url],
                           capture_output=True, text=True)
        try:
            itens = json.loads(r.stdout).get("entries", [])
        except json.JSONDecodeError:
            itens = []
        for v in itens:
            titulo = v.get("title") or ""
            if (v.get("id") and (v.get("duration") or 0) >= 30 * 60 and GTA6.search(titulo)
                    and not GTA5.search(titulo)):
                vistos[v["id"]] = v
    lista = []
    for v in sorted(vistos.values(), key=lambda v: -(v.get("view_count") or 0))[: a.quantas * 3]:
        if len(lista) >= a.quantas:
            break
        # pula live trancada (idade, membros, privada) e live que ainda está ao vivo
        r = subprocess.run(ytdlp() + ["--print", "%(live_status)s", "--no-warnings", "-q",
                                      f"https://www.youtube.com/watch?v={v['id']}"], capture_output=True, text=True)
        situacao = r.stdout.strip()
        if r.returncode == 0 and situacao not in ("is_live", "is_upcoming", "post_live"):
            lista.append(v)
        else:
            motivo = "ainda ao vivo" if situacao in ("is_live", "is_upcoming", "post_live") else "trancada"
            print(f"  (pulei '{(v.get('title') or '')[:55]}': {motivo})")
    if not lista:
        print("Não achei lives longas de GTA 6 publicadas hoje. Tente com um link direto.")
        return
    print(f"As {len(lista)} maiores lives de GTA 6 de hoje:\n")
    for i, v in enumerate(lista, 1):
        print(f"  {i}. {v.get('title')}\n     {v.get('channel') or v.get('uploader')} | "
              f"{hms(v.get('duration') or 0)} | {v.get('view_count') or 0:,} views\n"
              f"     https://www.youtube.com/watch?v={v['id']}\n".replace(",", "."))


AINDA = ("\nAINDA TRABALHANDO (é normal, live longa demora). O trabalho continua sozinho em segundo plano.\n"
         "Rode este MESMO comando de novo pra acompanhar. Nada recomeça do zero.")


def _rodar_trabalho(pasta, nome, argv, espera):
    import tarefa
    situacao = tarefa.acompanhar(pasta, nome, argv, espera)
    if situacao == "rodando":
        print(AINDA)
        return False
    if situacao == "erro":
        msg = tarefa.explicar_erro(pasta, nome)
        if "NÃO" in msg or "NAO" in msg:
            print("\n  ✗ " + msg.strip())
        sys.exit("\nDEU ERRO (mostrei acima). Rode o mesmo comando de novo: ele continua de onde parou. "
                 "Se repetir, rode 'instalar' antes.")
    return True


def preparar(a):
    from ouvir import ler_live
    for link in a.links:
        pasta = ler_live(link)
        argv = [str(pasta), a.modelo or "", a.idioma or "", str(a.trechos)]
        if not _rodar_trabalho(pasta, "preparar", argv, a.esperar):
            return
        print(f"\nPRONTO PRA ESCOLHER: {pasta.name}")
        print(f"  Leia: {pasta / 'candidatos.txt'}")
        print(f"  Escreva os momentos em: {pasta / 'momentos' / 'candidatos.json'}")
        print(f"  Depois rode: escolher {pasta.name} --manter 3   (ou 5, ou quantos a pessoa pediu)")


def escolher(a):
    import tarefa
    from cortar import escolher as esc
    pasta = pasta_da_live(a.live)
    if not (pasta / "candidatos.txt").exists():
        sys.exit("Essa live ainda não terminou de ser escutada. Rode antes: preparar LINK")
    esc(pasta, a.manter, auto=a.auto)
    tarefa.limpar(pasta, "fazer")  # escolheu de novo: o próximo 'fazer' monta o que mudou
    print(f"\nPróximo: fazer {pasta.name}")


def fazer(a):
    import tarefa
    from cortar import definir_saida, pasta_saida
    pasta = pasta_da_live(a.live)
    if not (pasta / "escolhidos.json").exists():
        sys.exit("Nenhum corte escolhido ainda. Rode antes: escolher " + pasta.name)
    if (a.criador or a.nome_live) and (pasta / ".fazer.pid").exists():
        sys.exit("Os cortes dessa live ainda estão sendo montados. Rode 'fazer " + pasta.name + "' até aparecer "
                 "CORTES PRONTOS e só depois troque o nome da pasta.")
    if definir_saida(pasta, a.criador, a.nome_live) and (a.criador or a.nome_live):
        tarefa.limpar(pasta, "fazer")  # pasta de saída nova: o próximo 'fazer' move os cortes pra lá
    destino = pasta_saida(pasta)
    print(f"Os cortes vão pra: {destino}")
    if _rodar_trabalho(pasta, "fazer", [str(pasta), a.modelo or "", "palavrao" if a.palavrao else ""], a.esperar):
        print(f"\nCORTES PRONTOS em {destino} (cada .mp4 tem um .txt com a legenda do post)")


def folhas(a):
    from comum import segundos
    from folhas import pasta_das_folhas
    pasta = pasta_da_live(a.live)
    de = segundos(a.de) if a.de else 0.0
    ate = segundos(a.ate) if a.ate else None
    if a.a_cada <= 0:
        sys.exit("--a-cada precisa ser maior que zero (ex.: 30 pra live inteira, 5 pra um pedaço).")
    nome = f"folhas_{a.a_cada:g}_{int(de)}_{int(ate) if ate else 'fim'}".replace(".", "-")
    if _rodar_trabalho(pasta, nome, [str(pasta), str(a.a_cada), str(de), str(ate or "")], a.esperar):
        saida = pasta_das_folhas(pasta, a.a_cada, de, ate)
        print(f"\nFOLHAS PRONTAS em {saida}")
        for arq in sorted(saida.glob("*.jpg")):
            print(f"  {arq}")


def registrar(a):
    """Guarda o registro em texto da live em DIR/CRIADOR/LIVE (o mesmo desenho das pastas dos vídeos)."""
    from comum import gravar_json
    from cortar import cortes_prontos, ler_tolerante, pasta_saida
    pasta = pasta_da_live(a.live)
    prontos = cortes_prontos(pasta)
    if not prontos:
        sys.exit("Essa live ainda não tem cortes prontos. Rode antes: fazer " + pasta.name)
    criador_live = pasta_saida(pasta).relative_to(CORTES)  # CRIADOR/LIVE
    destino = Path(a.para).expanduser() / criador_live
    (destino / "legendas").mkdir(parents=True, exist_ok=True)
    shutil.copy(pasta / "info.json", destino / "info.json")
    shutil.copy(pasta / "escolhidos.json", destino / "escolhidos.json")
    momentos = []
    for arq in sorted((pasta / "momentos").glob("*.json")):
        momentos += ler_tolerante(arq) or []
    gravar_json(destino / "momentos.json", momentos)
    nomes = {f.stem for f in prontos}
    for velho in (destino / "legendas").glob("*.txt"):
        if velho.stem not in nomes:
            velho.unlink()
    for f in prontos:
        shutil.copy(f.with_suffix(".txt"), destino / "legendas" / f"{f.stem}.txt")
    print(f"Registro guardado em {destino} ({len(prontos)} cortes, {len(momentos)} momentos)")


def automatico(a):
    """Tudo sozinho, sem a IA ler nada: escuta, pega os trechos mais quentes e monta. Pra IA fraca ou com pressa."""
    import tarefa
    from cortar import escolher as esc
    from ouvir import ler_live
    pasta = ler_live(a.link)
    if not _rodar_trabalho(pasta, "preparar", [str(pasta), "", "", "12"], a.esperar):
        return
    if not (pasta / "escolhidos.json").exists() or not (pasta / ".auto").exists():
        esc(pasta, a.quantos, auto=True)
        (pasta / ".auto").write_text("ok")
        tarefa.limpar(pasta, "fazer")
    if _rodar_trabalho(pasta, "fazer", [str(pasta), ""], a.esperar):
        from cortar import pasta_saida
        print(f"\nCORTES PRONTOS em {pasta_saida(pasta)}")


def _trabalho(a):
    """Roda em segundo plano (chamado pelo próprio clip.py)."""
    import tarefa
    pasta = Path(a.args[0])
    if a.nome == "preparar":
        from ouvir import trabalho_preparar
        modelo, idioma, trechos = (a.args[1] or None), (a.args[2] or None), int(a.args[3] or 12)
        tarefa.executar(pasta, "preparar", lambda: trabalho_preparar(pasta, modelo, idioma, trechos))
    elif a.nome == "fazer":
        from cortar import MODELO_LEGENDA, fazer as faz
        sem_palavrao = not (len(a.args) > 2 and a.args[2] == "palavrao")
        tarefa.executar(pasta, "fazer", lambda: faz(pasta, a.args[1] or MODELO_LEGENDA, sem_palavrao))
    elif a.nome.startswith("folhas"):
        from folhas import fazer_folhas
        a_cada, de, ate = float(a.args[1]), float(a.args[2]), (float(a.args[3]) if a.args[3] else None)
        tarefa.executar(pasta, a.nome, lambda: fazer_folhas(pasta, a_cada, de, ate))


def status(_):
    if not TRABALHO.exists() or not any(TRABALHO.iterdir()):
        print("Nenhuma live ainda.")
        return
    for p in sorted(TRABALHO.iterdir()):
        if not p.is_dir():
            continue
        info = ler_json(p / "info.json", {})
        nb = len(list((p / "blocos").glob("bloco_*.txt")))
        nm = len(list((p / "momentos").glob("bloco_*.json")))
        esc = ler_json(p / "escolhidos.json", {}).get("cortes")
        from cortar import cortes_prontos
        prontos = len(cortes_prontos(p)) or len(list((CORTES / p.name).glob("corte_*.mp4")))
        saida = (info.get("saida") or {})
        rodando = [f.name[1:-4] for f in p.glob(".*.pid")]
        escutado = "sim" if (p / "candidatos.txt").exists() else f"{len(list((p / 'escuta').glob('*.json')))} partes"
        print(f"{p.name}\n  {info.get('title', '')}\n  escutada: {escutado} | escolhidos: "
              f"{len(esc) if esc else 0} | cortes prontos: {prontos}"
              + (f" | RODANDO AGORA: {', '.join(rodando)}" if rodando else "")
              + (f"\n  cortes em: {CORTES / saida['criador'] / saida['live']}" if saida else ""))


def certificados():
    """o Python do python.org (Mac) não acha os certificados sozinho: usa os do certifi"""
    try:
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
    except ImportError:
        pass


def utf8():
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main():
    utf8()
    no_ambiente()
    certificados()
    ap = argparse.ArgumentParser(description="Clipper do GTA 6")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("instalar").set_defaults(f=instalar)
    b = sub.add_parser("buscar")
    b.add_argument("--quantas", type=int, default=7)
    b.add_argument("--termos", nargs="+", default=["GTA 6 live", "GTA 6 ao vivo", "GTA VI stream"])
    b.set_defaults(f=buscar)
    p = sub.add_parser("preparar")
    p.add_argument("links", nargs="+")
    p.add_argument("--modelo", default=None, help="modelo de escuta (padrão: base; tiny em PC fraco)")
    p.add_argument("--idioma", default=None, help="pt, en… (vazio = detecta sozinho)")
    p.add_argument("--trechos", type=int, default=12, help="quantos trechos quentes a IA vai ler")
    p.add_argument("--esperar", type=int, default=None, help="segundos acompanhando antes de devolver")
    p.set_defaults(f=preparar)
    e = sub.add_parser("escolher")
    e.add_argument("live")
    e.add_argument("--manter", type=int, default=3)
    e.add_argument("--auto", action="store_true", help="ignora a IA e usa os trechos mais quentes")
    e.set_defaults(f=escolher)
    f = sub.add_parser("fazer")
    f.add_argument("live")
    f.add_argument("--modelo", default=None, help="modelo da legenda (padrão: large-v3; small em PC fraco)")
    f.add_argument("--criador", default=None, help='nome da pasta do criador (padrão: o canal, ex. "FELIPE FARIAS TV")')
    f.add_argument("--live", dest="nome_live", default=None,
                   help='nome da pasta da live (padrão: o título, ex. "LIVE PRIMEIRA PESSOA")')
    f.add_argument("--palavrao", action="store_true", help="deixa o palavrão escrito na legenda (padrão: C*RALHO)")
    f.add_argument("--esperar", type=int, default=None)
    f.set_defaults(f=fazer)
    fo = sub.add_parser("folhas")
    fo.add_argument("live")
    fo.add_argument("--a-cada", type=float, default=30, help="segundos entre um quadro e outro (padrão 30)")
    fo.add_argument("--de", default=None, help="começo do pedaço (ex. 01:12:00)")
    fo.add_argument("--ate", default=None, help="fim do pedaço (ex. 01:15:00)")
    fo.add_argument("--esperar", type=int, default=None)
    fo.set_defaults(f=folhas)
    t = sub.add_parser("automatico")
    t.add_argument("link")
    t.add_argument("--quantos", type=int, default=3)
    t.add_argument("--esperar", type=int, default=None)
    t.set_defaults(f=automatico)
    w = sub.add_parser("_trabalho")
    w.add_argument("nome")
    w.add_argument("args", nargs="*")
    w.set_defaults(f=_trabalho)
    sub.add_parser("status").set_defaults(f=status)
    r = sub.add_parser("registrar")
    r.add_argument("live")
    r.add_argument("--para", required=True, help="pasta onde guardar (ex.: a pasta criadores do repositório)")
    r.set_defaults(f=registrar)
    a = ap.parse_args()
    if getattr(a, "esperar", 0) is None:
        import tarefa
        a.esperar = tarefa.ESPERA
    if a.f is not instalar:
        ffmpeg_embutido()
    a.f(a)


if __name__ == "__main__":
    main()
