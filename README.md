# Assistente Henshin: assistente de voz gratuito para Windows

Um assistente de voz estilo Alexa que roda no seu PC, em português do Brasil, sem pagar nada e sem enviar sua voz para a nuvem.

- Você diz **"Henshin"** e ele fica ativo. Daí em diante, cada frase é um comando, sem repetir a palavra.
- Você diz **"Castoff"** e ele volta a esperar.
- A cada ativação ele toca um som de transformação sorteado da sua coleção e mostra uma abertura na tela.

O reconhecimento de voz (Whisper) e o "cérebro" (Ollama) rodam **no seu computador**. Usam a internet: a voz que responde (edge-tts, que recebe o texto da resposta) e os comandos que consultam algo, como previsão do tempo, Wikipédia, notícias e pesquisas.

## O que ele faz

| Diga… | O que acontece |
|---|---|
| "abra o Spotify", "abrir a calculadora" | abre qualquer app do Menu Iniciar |
| "abra o Bloco de Notas e escreva olá, tudo bem" | abre o app e digita o texto |
| "pesquise bolo de cenoura", "no Chrome, pesquise…" | abre a pesquisa numa nova guia |
| "toca lo-fi no YouTube" | abre o YouTube já pesquisando |
| "toque minhas músicas no Spotify", "toque Queen no Spotify", "dê play" | abre as músicas curtidas ou a busca no app do Spotify e dá play |
| "quais guias estão abertas?", "fecha a guia do YouTube" | lê e fecha guias do navegador |
| "quais são meus favoritos?" | lê os favoritos do navegador |
| "aumenta o volume", "pausa a música" | volume e mídia |
| "timer de 10 minutos", "alarme às 7", "me lembra de…" | timers, alarmes e lembretes |
| "anota comprar pão", "lê minhas notas" | anotações |
| "como está o tempo?" | previsão do tempo |
| "quem foi Santos Dumont?" | resumo da Wikipédia |
| "que horas são?", "que dia é hoje?" | hora e data |
| "bota o OBS e o Discord pra funcionar", "o som tá muito alto" | entende pedidos em linguagem livre, até vários de uma vez |
| "abra a calculadora e clique no cinco" | clica em botões da janela que está na frente |
| "onde assisto Naruto?", "onde leio o mangá Chainsaw Man?", "onde tem o jogo Hollow Knight?" | fala os serviços oficiais (JustWatch, AniList, Steam, Epic), sem abrir o navegador |
| "animes da nova temporada", "que anime sai hoje?" | fala os lançamentos e em qual serviço passam (AniList) |
| "sinopse de Frieren", "e a sinopse do segundo?" | conta a sinopse em português |
| "tem promoção de mangá?", "quanto custa o mangá One Piece?" | compara preços de Panini, Livrarias Curitiba, Martins Fontes e NewPOP |
| "pesquisa a história do samba e me fala" | pesquisa e responde por voz |
| "qual é a minha agenda?", "como tá meu PC?", "tira um print" | resumo do dia, memória e disco, captura de tela |
| "vamos conversar" … "chega de papo" | modo conversa: papo livre, como um amigo (veja abaixo) |
| qualquer outra pergunta | conversa com o modelo local (Ollama) |

Antes de clicar em botões sensíveis (enviar, apagar, comprar, confirmar…), ele pergunta e só continua se você disser "sim". Pedidos livres passam por um modelo pequeno, que pode se enganar.

## Modo conversa

Perguntas e cumprimentos ("tudo bem?", "me conta uma piada") ele já responde a qualquer momento, como um amigo. Frases soltas da casa ou da TV, sem pergunta, ele ignora. Para um papo mais longo, diga **"vamos conversar"** e ele passa a bater papo, lembrando do que foi dito. Diga **"chega de papo"** para voltar aos comandos. Comandos diretos ("abre o Discord") continuam funcionando no meio do papo.

- **Modelo maior (opcional):** rode `ollama pull qwen2.5:7b` (cerca de 5 GB). Com `PAPO_FIXO = True` (padrão), ele fica sempre pronto na placa de vídeo (uns 4 GB, exige NVIDIA) e o modelo leve dos comandos roda no processador. Com OBS ou jogo aberto, ele libera a placa sozinho e o papo usa o modelo leve. A primeira carga depois de ligar o PC pode levar alguns minutos.
- **Fatos:** quando você pergunta um fato, ele procura o assunto na Wikipédia e no Google Notícias antes de responder. Mesmo assim, pode errar.
- **Memória:** no fim do papo, ele guarda gostos e fatos que você contou em `memoria.json`, só no seu PC. Esse texto influencia as respostas, que são enviadas à voz online. Diga "o que você sabe sobre mim?", "esquece isso" ou "esquece tudo". Para desligar, use `CONVERSA_APRENDE = False`.
- **Interromper a fala:** `ctrl+alt+space`.

## Requisitos

- Windows 10 ou 11
- Microfone
- Cerca de 4 GB livres (modelos de voz e de conversa)
- 8 GB de RAM ou mais recomendados

O instalador baixa o Python 3.12 e o Ollama pelo `winget` se eles ainda não estiverem instalados.

## Instalação

1. Baixe o projeto: botão verde **Code → Download ZIP**. Depois extraia o ZIP.
2. Dê dois cliques em **`instalar.bat`**.
   - Ele copia tudo para `%USERPROFILE%\AssistenteVoz`, cria o ambiente Python, instala as dependências e baixa o modelo `qwen2.5:3b` (cerca de 2 GB).
   - No final, ele pergunta se o assistente deve iniciar junto com o Windows.
   - Se ele instalar o Python, feche a janela e rode `instalar.bat` de novo.
3. Na primeira vez, abra **`iniciar-com-console.bat`** na pasta `%USERPROFILE%\AssistenteVoz`. Ele baixa o modelo do Whisper e mostra o que está ouvindo.
4. Quando aparecer `Pronto. Diga "Henshin"…`, é só falar.

Nas próximas vezes, use `iniciar.bat`, que roda em segundo plano com um ícone perto do relógio. O "Sair" desse ícone fecha o assistente.

Quer um ícone de verdade para abrir com dois cliques? Rode `lancador\compilar.bat`. Ele gera o `Kamen NW.exe` (um lançador de ~40 KB, compilado pelo próprio Windows, sem instalar nada) na pasta do assistente. Depois crie um atalho dele na Área de Trabalho. Se o assistente já estiver aberto, o lançador só avisa.

## Sons e abertura (traga os seus)

**Os sons e o vídeo não vêm no repositório**, porque são trechos de obras com direitos autorais. Sem eles, o assistente funciona do mesmo jeito: usa bipes e uma animação desenhada.

Para personalizar:

- **Sons de ativação (sorteados):** coloque seus áudios (mp3, wav, m4a…) em `%USERPROFILE%\Music\Rider` e rode **`preparar-henshins.bat`**.
  - Ele recorta o trecho mais forte de cada áudio, iguala o volume e salva em `sons\henshin\`.
  - A cada "Henshin" toca um diferente, sem repetir até passar por todos.
  - Para escolher o trecho na mão, edite `CORTES` em `preparar_henshins.py`.
- **Som do "Castoff":** salve como `sons\castoff.wav` (ou .mp3).
- **Abertura em vídeo:** rode o comando abaixo.

  ```
  venv\Scripts\python preparar_abertura.py --video "C:\caminho\do\video.mp4" --inicio 10 --fim 14
  ```

  Ele gera `sons\abertura.mp4`, que toca quando o assistente liga. Um clique pula a abertura.

## Configuração

Tudo fica no topo de `assistente.py`:

| Opção | Para quê |
|---|---|
| `WAKE_WORDS` / `STOP_WORDS` | trocar "Henshin" e "Castoff" por outras palavras |
| `VOZ` | `pt-BR-FranciscaNeural` (feminina) ou `pt-BR-AntonioNeural` (masculina) |
| `OLLAMA_MODEL` | `qwen2.5:7b` se o PC for forte |
| `APELIDO` | como ele te chama |
| `GIRIAS`, `SAUDAR_AO_ATIVAR` | respostas com gírias cariocas e saudação depois do som |
| `PALAVROES` | `True` deixa ela soltar palavrão carioca como interjeição (nunca contra você); vem `False` |
| `ZOEIRA_PESADA` | `True` libera mano/mermão e xingamento de brincadeira quando ela não entende (nunca preconceito); vem `False` |
| `HENSHIN_SEMPRE` | `True` = diga "Henshin" antes de cada comando; `False` = "Henshin" abre uma sessão até "Castoff" |
| `MIC_NOME` | parte do nome do microfone que ela sempre usa (ex.: o do seu fone); se ele sumir, ela fica surda em vez de usar outro. Vazio = microfone padrão do Windows |
| `CONVERSA_MODEL` | modelo usado no modo conversa |
| `WHISPER_MODEL` | `base` (mais rápido) ou `medium` (mais preciso) |
| `MIC_DEVICE` | número do microfone (veja `testar-microfone.bat`) |
| `HOTKEY` | atalho de teclado que ativa sem falar (padrão `ctrl+alt+space`) |
| `ABERTURA` | `"video"` ou `"desenho"` |

## Problemas comuns

- **Não reconhece "Henshin":**
  - Rode `testar-microfone.bat`. Ele mostra o microfone, o volume e o que o Whisper entendeu.
  - Ajuste `SILENCE_RMS` ou `MIC_DEVICE`. Por padrão só "Henshin" exato ativa (`WAKE_EXATA = True`); para aceitar palavras parecidas, use `WAKE_EXATA = False` e ajuste `WAKE_MATCH`.
- **Voz robótica:** a voz natural falhou e ele caiu na voz do Windows.
  - Rode `testar-voz.bat`.
  - Se precisar, rode `atualizar-voz.bat`.
- **Fechou sozinho:** veja `%USERPROFILE%\AssistenteVoz\falhas.log` e `assistente.log`.
- **Gerar um .exe:** `criar_executavel.bat`. É experimental; `iniciar.bat` é o caminho confiável.

## Como funciona

```
microfone → detecção de fala → Whisper (local) → comando local?  → executa
                                               ↘ senão → Ollama (local) → ações ou resposta
                                                                    ↓
                                                     edge-tts (ou voz do Windows) fala
```

Feito em Python 3.12 com faster-whisper, Ollama, edge-tts, sounddevice, PyAV, pystray, keyboard e uiautomation.

## Licença

Código sob a licença MIT (veja `LICENSE`): pode usar, modificar e distribuir, mantendo o aviso de autoria. Os sons e vídeos que você colocar são seus e não fazem parte da licença.
