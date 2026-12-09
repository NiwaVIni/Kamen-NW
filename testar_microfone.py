"""
Teste do microfone e do reconhecimento de voz.
Mostra os microfones, mede o volume do ambiente e da sua voz, sugere o valor
de SILENCE_RMS e mostra o que o Whisper entende quando voce diz "Henshin".
"""
import math

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

import assistente as a

SR = a.SAMPLE_RATE


def gravar(segundos, device):
    audio = sd.rec(int(segundos * SR), samplerate=SR, channels=1,
                   dtype="int16", device=device)
    sd.wait()
    return audio[:, 0]


def niveis(pcm, bloco=a.FRAME):
    return [a.rms(pcm[i:i + bloco]) for i in range(0, len(pcm) - bloco, bloco)]


def main():
    print("=== MICROFONES DISPONIVEIS ===")
    entradas = [(i, d) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
    padrao = sd.default.device[0]
    for i, d in entradas:
        marca = "  <- padrao do Windows" if i == padrao else ""
        print(f"  [{i}] {d['name']}{marca}")
    resp = input("\nNumero do microfone a testar (Enter = padrao): ").strip()
    device = int(resp) if resp.isdigit() else None

    print("\n1) Fique em SILENCIO por 3 segundos...")
    input("   Aperte Enter e fique quieto. ")
    ruido = np.median(niveis(gravar(3, device)))

    print("\n2) Agora, depois de apertar Enter, diga em voz normal:")
    print('   "Henshin, que horas sao?"  (voce tem 4 segundos)')
    input("   Aperte Enter e fale. ")
    voz = gravar(4, device)
    n = niveis(voz)
    pico = float(np.percentile(n, 90))

    print("\n=== RESULTADO DO VOLUME ===")
    print(f"  Ruido do ambiente: {ruido:.0f}")
    print(f"  Sua voz (tipico):  {pico:.0f}")
    print(f"  SILENCE_RMS atual no programa: {a.SILENCE_RMS}")
    sugestao = max(100, int(math.sqrt(max(ruido, 1) * max(pico, 1))))
    if pico < 150:
        print("  PROBLEMA: o microfone esta captando quase nada. Confira o microfone")
        print("  escolhido, o volume de entrada do Windows e a permissao de microfone.")
    elif pico <= a.SILENCE_RMS:
        print(f"  PROBLEMA: sua voz esta ABAIXO do limite {a.SILENCE_RMS}. Por isso o")
        print("  programa nunca percebe que voce falou.")
    else:
        print("  Volume ok: sua voz passa do limite atual.")
    print(f"  Valor sugerido para SILENCE_RMS: {sugestao}")
    if device is not None:
        print(f"  Valor para MIC_DEVICE: {device}")

    print("\n=== O QUE O WHISPER ENTENDEU ===")
    print("  Carregando modelo (a primeira vez baixa arquivos)...")
    modelo = WhisperModel(a.WAKE_MODEL, device="cpu", compute_type="int8")
    texto = a.transcribe(modelo, voz)
    print(f"  Texto: {texto!r}")
    resto = a.strip_wake_word(texto)
    if resto is None:
        print('  A palavra "Henshin" NAO foi reconhecida nesse texto.')
        print("  Se o texto veio parecido (ex.: 'renchin', 'enshin'), baixe WAKE_MATCH")
        print("  para 0.6 no assistente.py. Se veio vazio, o problema e o volume/microfone.")
    else:
        print(f'  "Henshin" reconhecida! Comando que veio depois: {resto!r}')


if __name__ == "__main__":
    main()
