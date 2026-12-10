# voice-cmc

[English](README.md)

Plugin do Claude Code que fala, em voz alta, qual sessão terminou e qual precisa da sua autorização.
Feito para quem trabalha com várias sessões ao mesmo tempo e perde as notificações.

> "Ana, a sessão página de checkout ficou pronta."

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/panel-dark-pt.png">
  <img src="docs/images/panel-pt.png" alt="Painel de ajustes: voz, volume, pausa e silêncio" width="760">
</picture>

## Recursos

- **Diz qual sessão** terminou ou precisa da sua permissão, pelo título.
- **Uma voz por vez**, mesmo com muitas sessões abertas, e o Claude nunca espera por ela.
- **Controle total:** liga e desliga, pausa, horário de silêncio, volume, velocidade, pronúncia.
- **Painel de ajustes** no navegador, ou pedidos normais ao Claude.
- **Centenas de vozes naturais grátis**, ou uma que funciona sem internet.
- **Português e inglês.** Sem telemetria e sem gastar tokens do Claude nos avisos.

## Documentação

**[Guia completo](docs/GUIDE.pt-BR.md):** [instalação passo a passo](docs/GUIDE.pt-BR.md#instalação-passo-a-passo) ·
[painel](docs/GUIDE.pt-BR.md#o-painel-de-ajustes) · [comandos](docs/GUIDE.pt-BR.md#todos-os-comandos) ·
[vozes](docs/GUIDE.pt-BR.md#vozes-e-motores) · [configuração](docs/GUIDE.pt-BR.md#arquivo-de-configuração) ·
[privacidade](docs/GUIDE.pt-BR.md#privacidade-e-arquivos) · [problemas](docs/GUIDE.pt-BR.md#solução-de-problemas) ·
[atualizar e desinstalar](docs/GUIDE.pt-BR.md#atualizar-e-desinstalar) · [perguntas](docs/GUIDE.pt-BR.md#perguntas-frequentes)

Usado todo dia no Windows 11; macOS e Linux ainda precisam de teste em máquinas reais.

## Instalação

Você precisa do Claude Code, do Python 3.10 ou mais novo e de um tocador de áudio (o `ffplay`, que vem
no [FFmpeg](https://ffmpeg.org/download.html), ou o `mpv`; o macOS já tem um).

```bash
python -m pip install edge-tts
```

Depois, dentro do Claude Code:

```
/plugin marketplace add dicmc/voice-cmc
/plugin install voice-cmc@voice-cmc
```

Abra uma sessão nova e configure em português:

```
/voice-cmc:voice language pt
/voice-cmc:voice voice pt-BR-AntonioNeural
```

## Controle da voz

Rode `/voice-cmc:voice panel` para abrir a tela de ajustes no navegador, use os comandos abaixo ou peça ao Claude ("silencia a voz por duas horas").

| Comando | O que faz |
|---|---|
| `/voice-cmc:voice status` | Mostra o que está ligado e por que está quieta |
| `/voice-cmc:voice off` / `on` | Desliga ou liga tudo |
| `/voice-cmc:voice shortcuts` | Atalhos na Área de Trabalho para ligar/desligar a voz e abrir o painel com um clique, sem abrir o Claude |
| `/voice-cmc:voice snooze 2h` | Pausa por um tempo (`snooze end` encerra) |
| `/voice-cmc:voice quiet 22:00-08:00` | Horário de silêncio diário (`quiet off`) |
| `/voice-cmc:voice event stop off` | Só fala quando há pedido de permissão |
| `/voice-cmc:voice voices pt-BR` | Lista as vozes |
| `/voice-cmc:voice voice pt-BR-AntonioNeural` | Troca a voz, tocando uma amostra antes |
| `/voice-cmc:voice offline` | Baixa e usa uma voz que não precisa de internet |
| `/voice-cmc:voice effect butler` | Voz mais grave, estilo mordomo (`effect none` desfaz) |
| `/voice-cmc:voice volume 60` | Volume, de 0 a 100 |
| `/voice-cmc:voice rate 10` | Velocidade, de -50 a 100 por cento |
| `/voice-cmc:voice name Ana` | Como a voz chama você |
| `/voice-cmc:voice pronounce nginx = engine x` | Corrige a pronúncia de uma palavra |
| `/voice-cmc:voice doctor` | Descobre o que falta instalar |

As configurações ficam em `~/.claude/voice-cmc/config.json`.

## Motores de voz

- `edge` (padrão): natural e grátis, precisa de internet.
- `piper`: voz boa que roda no seu computador, sem internet. É opcional: instale com
  `python -m pip install piper-tts` e rode `/voice-cmc:voice offline` (baixa 60 MB). Depois disso,
  ela também assume sozinha quando a internet falhar.
- `system`: voz do próprio sistema, funciona sem internet.
- `command`: qualquer programa seu que transforme texto em WAV. O exemplo está no
  [README em inglês](README.md#voice-engines). Só clone uma voz com autorização da pessoa.

## Privacidade

No motor `edge`, a frase falada, que inclui o **título da sessão**, vai para o serviço de voz da
Microsoft. Para manter tudo no seu computador, use `offline` ou `engine system`. O plugin lê a transcrição local
da sessão apenas para achar o título e não envia telemetria.

## Licença

[MIT](LICENSE).
