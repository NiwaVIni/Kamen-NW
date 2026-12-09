"""
Recorta um trecho de um video para ser a abertura do assistente (tocada quando ele liga).
Gera sons/abertura.mp4 (so imagem, 960x540) e sons/abertura.wav (o som do trecho, com fades).

Uso:
  venv\\Scripts\\python preparar_abertura.py                       (usa o video e o trecho padrao)
  venv\\Scripts\\python preparar_abertura.py --inicio 36.9 --fim 41.6
  venv\\Scripts\\python preparar_abertura.py --video "C:\\...\\outro.mp4" --inicio 10 --fim 18
"""
import argparse
from fractions import Fraction
import os
import wave

import av
import numpy as np

PASTA = os.path.dirname(os.path.abspath(__file__))
VIDEO_PADRAO = os.path.join(os.path.expanduser("~"), "Videos", "abertura.mp4")  # troque pelo seu video
INICIO, FIM = 0.0, 4.0          # trecho em segundos (use --inicio e --fim para escolher outro)
LARG, ALT = 960, 540
FADE_ENTRADA, FADE_SAIDA = 0.05, 0.5


def recortar(video, inicio, fim):
    sons = os.path.join(PASTA, "sons")
    os.makedirs(sons, exist_ok=True)
    saida_mp4 = os.path.join(sons, "abertura.mp4")
    saida_wav = os.path.join(sons, "abertura.wav")

    # ---------- imagem ----------
    ent = av.open(video)
    vin = ent.streams.video[0]
    vin.thread_type = "AUTO"
    fps = vin.average_rate or 30
    sai = av.open(saida_mp4, "w")
    fps = Fraction(fps).limit_denominator(1001)
    vout = sai.add_stream("libx264", rate=fps)
    vout.width, vout.height, vout.pix_fmt = LARG, ALT, "yuv420p"
    vout.options = {"crf": "20", "preset": "medium"}
    ent.seek(int(max(0, inicio - 3) * 1e6))
    n = 0
    for f in ent.decode(vin):
        t = float(f.pts * vin.time_base)
        if t < inicio:
            continue
        if t >= fim:
            break
        img = f.reformat(width=LARG, height=ALT, format="yuv420p")
        img.pts = n
        img.time_base = 1 / fps
        for pkt in vout.encode(img):
            sai.mux(pkt)
        n += 1
    for pkt in vout.encode():
        sai.mux(pkt)
    sai.close()
    ent.close()

    # ---------- som ----------
    ent = av.open(video)
    ain = ent.streams.audio[0]
    sr = ain.rate
    res = av.AudioResampler(format="s16", layout="stereo", rate=sr)
    ent.seek(int(max(0, inicio - 3) * 1e6))
    partes, t_ini = [], None
    for f in ent.decode(ain):
        t = float(f.pts * ain.time_base)
        if t > fim + 1:
            break
        for r in res.resample(f):
            if t_ini is None:
                t_ini = t
            partes.append(r.to_ndarray().reshape(-1, 2))
    ent.close()
    dados = np.concatenate(partes).astype(np.float32) / 32768.0
    a = int((inicio - t_ini) * sr)
    dados = dados[max(0, a):max(0, a) + int((fim - inicio) * sr)]
    fi, fo = int(FADE_ENTRADA * sr), int(FADE_SAIDA * sr)
    dados[:fi] *= np.linspace(0, 1, fi)[:, None]
    dados[-fo:] *= np.linspace(1, 0, fo)[:, None]
    pico = float(np.abs(dados).max()) or 1.0
    dados *= min(1.0, 0.95 / pico)
    with wave.open(saida_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((dados * 32767).astype(np.int16).tobytes())
    print(f"Pronto: {n} quadros ({fim - inicio:.1f} s) -> {saida_mp4}")
    print(f"        som -> {saida_wav}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=VIDEO_PADRAO)
    ap.add_argument("--inicio", type=float, default=INICIO)
    ap.add_argument("--fim", type=float, default=FIM)
    a = ap.parse_args()
    recortar(a.video, a.inicio, a.fim)
