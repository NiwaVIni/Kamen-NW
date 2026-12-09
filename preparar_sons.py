"""
Prepara os sons do Henshin e do Kestoff a partir de um arquivo de audio seu.

Uso simples: coloque o arquivo (mp3, m4a, wav, webm...) na pasta "sons" com o nome
"original" (ex.: sons\\original.mp3) e rode preparar-sons.bat.
  - henshin.wav = o comeco do audio (tudo antes da ultima parte)
  - kestoff.wav = so a ultima parte do audio (o final)

Para escolher os trechos na mao (em segundos):
  preparar-sons.bat --henshin 0 6.5 --kestoff 30 34.9
"""
import argparse
import os
import sys
import wave

import numpy as np

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons")
TAXA = 44100


def carregar(caminho):
    import av
    partes = []
    with av.open(caminho) as container:
        resampler = av.AudioResampler(format="s16", layout="stereo", rate=TAXA)
        for frame in container.decode(audio=0):
            for f in resampler.resample(frame):
                partes.append(f.to_ndarray().reshape(-1, 2))
        for f in resampler.resample(None) or []:
            partes.append(f.to_ndarray().reshape(-1, 2))
    return np.concatenate(partes)


def trechos_com_som(audio, pausa_min=0.5):
    """Lista (inicio, fim) em segundos das partes com som, separadas por silencios."""
    janela = int(TAXA * 0.05)
    mono = audio.astype(np.float32).mean(axis=1)
    n = len(mono) // janela
    nivel = np.sqrt((mono[: n * janela].reshape(n, janela) ** 2).mean(axis=1))
    limite = max(nivel.max() * 0.06, np.percentile(nivel, 10) * 2, 30)
    ativo = nivel > limite
    trechos, ini, silencio = [], None, 0
    for i, a in enumerate(ativo):
        if a:
            if ini is None:
                ini = i
            silencio = 0
        elif ini is not None:
            silencio += 1
            if silencio * 0.05 >= pausa_min:
                trechos.append((ini * 0.05, (i - silencio + 1) * 0.05))
                ini, silencio = None, 0
    if ini is not None:
        trechos.append((ini * 0.05, (n - silencio) * 0.05))
    return [(a, b) for a, b in trechos if b - a >= 0.2]


def recorte(audio, ini, fim, borda=0.08):
    a = max(0, int((ini - borda) * TAXA))
    b = min(len(audio), int((fim + borda) * TAXA))
    pedaco = audio[a:b].astype(np.float32)
    fade = min(int(0.03 * TAXA), len(pedaco) // 2)  # evita estalos
    if fade:
        rampa = np.linspace(0, 1, fade)[:, None]
        pedaco[:fade] *= rampa
        pedaco[-fade:] *= rampa[::-1]
    return pedaco.astype(np.int16)


def salvar(nome, pedaco):
    for arq in os.listdir(PASTA):  # tira versoes antigas com outra extensao
        base, ext = os.path.splitext(arq)
        if base.lower() == nome and ext.lower() != ".wav":
            os.rename(os.path.join(PASTA, arq), os.path.join(PASTA, arq + ".antigo"))
    caminho = os.path.join(PASTA, nome + ".wav")
    with wave.open(caminho, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(pedaco.tobytes())
    print(f"  salvo: {caminho} ({len(pedaco) / TAXA:.1f} s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo", nargs="?", help="audio de origem (padrao: sons\\original.*)")
    ap.add_argument("--henshin", nargs=2, type=float, metavar=("INICIO", "FIM"))
    ap.add_argument("--kestoff", nargs=2, type=float, metavar=("INICIO", "FIM"))
    ap.add_argument("--ouvir", action="store_true", help="toca os sons no final")
    args = ap.parse_args()

    os.makedirs(PASTA, exist_ok=True)
    origem = args.arquivo
    if not origem:
        candidatos = [f for f in os.listdir(PASTA) if os.path.splitext(f)[0].lower() == "original"]
        if not candidatos:
            print(f"Coloque o arquivo de audio em {PASTA} com o nome 'original' (ex.: original.mp3).")
            return 1
        origem = os.path.join(PASTA, candidatos[0])

    print("Lendo", origem)
    audio = carregar(origem)
    total = len(audio) / TAXA
    trechos = trechos_com_som(audio)
    print(f"Duração: {total:.1f} s. Partes com som encontradas:")
    for i, (a, b) in enumerate(trechos, 1):
        print(f"  {i}) {a:5.1f}s até {b:5.1f}s")
    if not trechos:
        print("Não encontrei som no arquivo.")
        return 1

    if args.kestoff:
        k_ini, k_fim = args.kestoff
    else:
        k_ini, k_fim = trechos[-1]  # o final
    if args.henshin:
        h_ini, h_fim = args.henshin
    else:
        antes = [t for t in trechos if t[1] <= k_ini]
        h_ini, h_fim = (antes[0][0], antes[-1][1]) if antes else trechos[0]

    print(f"Henshin: {h_ini:.1f}s até {h_fim:.1f}s | Kestoff: {k_ini:.1f}s até {k_fim:.1f}s")
    salvar("henshin", recorte(audio, h_ini, h_fim))
    salvar("kestoff", recorte(audio, k_ini, k_fim))

    if args.ouvir:
        import sounddevice as sd
        for nome in ("henshin", "kestoff"):
            print("Tocando", nome, "...")
            with wave.open(os.path.join(PASTA, nome + ".wav")) as w:
                dados = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, 2)
            sd.play(dados, TAXA)
            sd.wait()
    print("Pronto! Reinicie o assistente para usar os sons novos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
