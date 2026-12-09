"""
Teste da voz do assistente.
Mostra se a voz natural (edge-tts) funciona neste computador e deixa voce
escutar cada voz em portugues para escolher a que prefere.
"""
import importlib.metadata
import os
import tempfile
import traceback

import assistente as a

FRASE = "Olá! Eu sou o seu assistente de voz. Hoje o dia está bonito, e eu estou pronto para ajudar."
VOZES = [
    ("pt-BR-FranciscaNeural", "Francisca (feminina)"),
    ("pt-BR-AntonioNeural", "Antonio (masculina)"),
    ("pt-BR-ThalitaMultilingualNeural", "Thalita (feminina, multilíngue)"),
]


def main():
    try:
        print("Versão do edge-tts:", importlib.metadata.version("edge-tts"))
    except Exception:
        print("edge-tts NÃO está instalado. Rode: venv\\Scripts\\python.exe -m pip install -U edge-tts")
        input("\nAperte Enter para sair.")
        return

    caminho = os.path.join(tempfile.gettempdir(), "teste_voz.mp3")
    funcionou = []
    for voz, nome in VOZES:
        print(f"\n=== {nome} ===")
        try:
            a.gerar_mp3(FRASE, caminho, voz)
            print("  1) Geração da voz pela internet: OK")
        except Exception as e:
            print(f"  1) Geração da voz pela internet: FALHOU -> {type(e).__name__}: {e}")
            print("     Causas comuns: sem internet, relógio do Windows errado, edge-tts desatualizado")
            print("     (rode: venv\\Scripts\\python.exe -m pip install -U edge-tts).")
            continue
        try:
            a.tocar_pyav(caminho)
            print("  2) Reprodução principal: OK")
            funcionou.append((voz, nome))
        except Exception as e:
            print(f"  2) Reprodução principal: FALHOU -> {type(e).__name__}: {e}")
            try:
                a.tocar_mediaplayer(caminho)
                print("  3) Reprodução pelo player do Windows: OK")
                funcionou.append((voz, nome))
            except Exception as e2:
                print(f"  3) Reprodução pelo player do Windows: FALHOU -> {type(e2).__name__}: {e2}")
                traceback.print_exc()

    print("\n=== Voz antiga do Windows (para comparar) ===")
    a.speak_windows(FRASE)

    print("\n=== RESUMO ===")
    if funcionou:
        print("Vozes naturais que funcionaram:", ", ".join(n for _, n in funcionou))
        print('Para trocar, abra assistente.py e mude a linha VOZ = "..." para o nome da voz preferida:')
        for voz, nome in funcionou:
            print(f'   VOZ = "{voz}"   # {nome}')
    else:
        print("Nenhuma voz natural funcionou. Copie as mensagens de erro acima e envie para o Claude.")
    try:
        os.remove(caminho)
    except OSError:
        pass
    input("\nAperte Enter para sair.")


if __name__ == "__main__":
    main()
