"""
Prepara a colecao de sons de Henshin (um e sorteado a cada ativacao do assistente).

Le todos os audios da pasta de origem (padrao: Musicas\\Rider), recorta o trecho da
transformacao, deixa todos no mesmo padrao (mesmo volume, mesmos fades, ate ~6 s) e salva em
sons\\henshin\\<nome>.wav. Rode preparar-henshins.bat sempre que colocar audios novos na pasta.

Cortes manuais (em segundos) ficam em CORTES; os outros sao achados sozinhos: o trecho de
~5 s com mais energia, ajustado para comecar e terminar em pontos mais baixos.
"""
import glob
import os
import re
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar_sons import TAXA, carregar  # noqa: E402

PASTA_ORIGEM = os.path.join(os.path.expanduser("~"), "Music", "Rider")
PASTA_SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons", "henshin")
DURACAO_ALVO = 5.0      # segundos procurados no corte automatico
DURACAO_MAX = 7.0       # limite dos cortes automaticos (os manuais podem passar)
VOLUME_ALVO = 0.16      # volume medio (RMS) de todos, para soarem iguais
PICO_MAX = 0.95

# palavra no nome do arquivo -> (inicio, fim) em segundos.
# Exemplos para os audios que o autor usou; troque pelos seus (arquivos sem corte manual usam o corte automatico).
CORTES = {
    "kabuto": (4.55, 8.75),   # "Henshin" + armadura (o Cast Off fica para o Castoff)
    "decade": (6.3, 13.25),   # "Kamen Ride: Decade" + a musica baixando (antes cortava no pico)
    "night": (8.3, 19.8),     # Night Rogue: "Mist Match!" ... "Bat!" ... "Fire!"
    "chaser": (12.5, 20.3),   # "Rider... Chaser!" (antes pegava so a musica depois da fala)
    "mach": (20.6, 26.45),    # musica subindo + "Rider... Mach!"
}


def nome_curto(arquivo):
    base = os.path.splitext(os.path.basename(arquivo))[0]
    m = re.search(r"Kamen Rider\s+([A-Za-z]+)|^([A-Za-z]+\s+[A-Za-z]+)\s+Henshin", base)
    nome = (m.group(1) or m.group(2)) if m else base
    return re.sub(r"[^a-z0-9]+", "_", nome.lower()).strip("_")[:30] or "henshin"


def energia(audio, janela_s=0.1):
    mono = audio.astype(np.float32).mean(axis=1)
    j = int(TAXA * janela_s)
    n = len(mono) // j
    return np.sqrt((mono[: n * j].reshape(n, j) ** 2).mean(axis=1)), janela_s


def corte_automatico(audio):
    """Trecho de ~DURACAO_ALVO s com mais energia, com as pontas puxadas para momentos mais baixos."""
    lv, js = energia(audio)
    tam = int(DURACAO_ALVO / js)
    if len(lv) <= tam:
        return 0.0, len(audio) / TAXA
    soma = np.convolve(lv, np.ones(tam), "valid")
    ini = int(np.argmax(soma))
    fim = ini + tam
    folga = int(1.0 / js)  # procura ate 1 s para os lados um ponto mais baixo
    a, b = max(0, ini - folga), ini + 1
    ini = a + int(np.argmin(lv[a:b]))
    a, b = fim - 1, min(len(lv), fim + folga)
    fim = a + int(np.argmin(lv[a:b]))
    fim = min(fim, ini + int(DURACAO_MAX / js))
    return ini * js, fim * js


def padronizar(pedaco):
    x = pedaco.astype(np.float32) / 32768.0
    rms = float(np.sqrt((x ** 2).mean())) or 1e-6
    x *= VOLUME_ALVO / rms
    pico = float(np.abs(x).max()) or 1e-6
    if pico > PICO_MAX:  # nao deixa estourar
        x *= PICO_MAX / pico
    entrada, saida = int(0.04 * TAXA), int(0.35 * TAXA)  # mesmo fade em todos
    x[:entrada] *= np.linspace(0, 1, entrada)[:, None]
    x[-saida:] *= np.linspace(1, 0, saida)[:, None]
    return (x * 32767).astype(np.int16)


def salvar_wav(caminho, dados):
    with wave.open(caminho, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(dados.tobytes())


def main():
    origem = sys.argv[1] if len(sys.argv) > 1 else PASTA_ORIGEM
    arquivos = sorted(f for f in glob.glob(os.path.join(origem, "*"))
                      if f.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm", ".opus", ".aac")))
    if not arquivos:
        print("Nenhum áudio encontrado em", origem)
        return 1
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    for f in arquivos:
        audio = carregar(f)
        chave = next((k for k in CORTES if k in os.path.basename(f).lower()), None)
        ini, fim = CORTES[chave] if chave else corte_automatico(audio)
        fim = min(fim, len(audio) / TAXA) if chave else min(fim, ini + DURACAO_MAX, len(audio) / TAXA)
        pedaco = padronizar(audio[int(ini * TAXA): int(fim * TAXA)])
        saida = os.path.join(PASTA_SAIDA, nome_curto(f) + ".wav")
        salvar_wav(saida, pedaco)
        print(f"{os.path.basename(saida):22} {ini:5.1f}s até {fim:5.1f}s ({fim - ini:.1f}s)"
              + ("  [corte manual]" if chave else ""))
    print(f"\nPronto: {len(arquivos)} henshins em {PASTA_SAIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
