# Guia do voice-cmc

[English](GUIDE.md) · [Voltar ao início](../README.pt-BR.md)

- [Instalação passo a passo](#instalação-passo-a-passo)
- [O painel de ajustes](#o-painel-de-ajustes)
- [Todos os comandos](#todos-os-comandos)
- [Vozes e motores](#vozes-e-motores)
- [Arquivo de configuração](#arquivo-de-configuração)
- [Privacidade e arquivos](#privacidade-e-arquivos)
- [Como funciona](#como-funciona)
- [Solução de problemas](#solução-de-problemas)
- [Atualizar e desinstalar](#atualizar-e-desinstalar)
- [Perguntas frequentes](#perguntas-frequentes)

## Instalação passo a passo

Você precisa do [Claude Code](https://code.claude.com/docs), do Python 3.10 ou mais novo, de um tocador de áudio e do `edge-tts`.

### 1. Python, tocador e voz

**Windows** (PowerShell):

```powershell
winget install Python.Python.3.13
winget install Gyan.FFmpeg
```

Feche e abra o terminal de novo. Depois:

```powershell
python -m pip install edge-tts
```

**macOS** (o tocador, `afplay`, já vem no sistema):

```bash
brew install python pipx
pipx install edge-tts
pipx ensurepath
```

**Linux** (Debian ou Ubuntu):

```bash
sudo apt install python3 pipx ffmpeg
pipx install edge-tts
pipx ensurepath
```

O `pipx` entra porque sistemas recentes recusam o `pip install` fora de um ambiente virtual.

### 2. O plugin

No terminal:

```bash
claude plugin marketplace add dicmc/voice-cmc
claude plugin install voice-cmc@voice-cmc
```

Dentro do Claude Code, dá para usar `/plugin marketplace add dicmc/voice-cmc` e
`/plugin install voice-cmc@voice-cmc`.

### 3. Português e teste

Feche o Claude Code por completo, abra uma **sessão nova** e rode:

```
/voice-cmc:voice doctor
/voice-cmc:voice language pt
/voice-cmc:voice voice pt-BR-AntonioNeural
```

O `doctor` não deve mostrar nenhuma linha com `MISSING`:

```
python    3.13.1  /usr/bin/python3
edge-tts  ok
offline   none (optional: voice.py offline)
player    ffplay
```

O último comando fala "Esta é a minha voz." A partir daí, toda sessão avisa sozinha.

## O painel de ajustes

```
/voice-cmc:voice panel
```

Ele abre no navegador, em português ou inglês conforme o idioma das frases, e acompanha o tema claro ou
escuro do sistema.

<img src="images/panel-pt.png" alt="Painel com todos os controles" width="760">

| Área | O que faz |
|---|---|
| Chave no topo | Liga ou desliga todos os avisos |
| **Voz** | Escolhe idioma e voz. **Ouvir** toca uma amostra; o botão ao lado passa a usá-la |
| **Estilo** | Natural ou o efeito mordomo, mais grave |
| **Som** | Volume e velocidade |
| **Você** | Como a voz chama você e o idioma das frases |
| **Palavras que soam erradas** | Escreva a palavra e como ela deve soar |
| **Pausar** | Silêncio de 30 minutos a 4 horas |
| **Horário de silêncio** | Silêncio todo dia entre dois horários |
| **Falar quando** | Escolhe os avisos: sessão terminou, pedido de permissão |
| **Testar uma frase** | Fala qualquer texto na hora |
| **Últimas falas** | Os avisos mais recentes; as falhas aparecem em vermelho |

Durante a pausa, o título muda e aparece o botão para voltar a falar:

<img src="images/panel-snoozed-pt.png" alt="Painel com a voz pausada" width="760">

Tema escuro:

<img src="images/panel-dark-pt.png" alt="Painel no tema escuro" width="760">

Tudo é salvo na hora. A página só abre no seu próprio computador e se encerra cerca de cinco minutos
depois de você fechar a aba.

## Todos os comandos

Digite depois de `/voice-cmc:voice` ou peça com suas palavras: "silencia a voz por duas horas".

| Comando | Exemplo | O que faz |
|---|---|---|
| `status` | `status` | O que está ligado, qual voz e por que está quieta |
| `panel` | `panel` | Abre o painel de ajustes |
| `on`, `off` | `off` | Liga ou desliga tudo; os dois encerram a pausa |
| `toggle` | `toggle` | Alterna ligado/desligado e fala "Voz ligada" ou "Voz desligada" |
| `shortcuts` | `shortcuts` | Cria dois atalhos na Área de Trabalho: **Voice on-off** e **Voice panel** |
| `snooze` | `snooze 30m`, `snooze 2h`, `snooze end` | Pausa temporária |
| `quiet` | `quiet 22:00-08:00`, `quiet off` | Silêncio diário; pode passar da meia-noite |
| `event` | `event stop off` | Escolhe os avisos: `stop` (terminou) e `permission` |
| `voices` | `voices pt-BR` | Lista as vozes da internet |
| `voice` | `voice pt-BR-AntonioNeural` | Toca uma amostra e troca; se falhar, mantém a anterior |
| `offline` | `offline` | Baixa (cerca de 60 MB) e usa uma voz sem internet |
| `engine` | `engine system` | `edge`, `piper`, `system` ou `command` |
| `effect` | `effect butler` | Voz mais grave; `effect none` desfaz |
| `volume` | `volume 60` | De 0 a 100 |
| `rate` | `rate 10` | Velocidade, de -50 a 100 por cento |
| `language` | `language pt` | Idioma das frases: `en` ou `pt` |
| `name` | `name Ana`, `name off` | Como a voz chama você |
| `pronounce` | `pronounce nginx = engine x` | Corrige uma palavra; `pronounce nginx =` remove |
| `say` | `say Hora do almoço` | Fala um texto na hora |
| `test` | `test` | Fala a frase de amostra |
| `log` | `log` | Os últimos 15 avisos |
| `doctor` | `doctor` | Descobre o que falta |

## Vozes e motores

| Motor | Qualidade | Internet | O que instalar |
|---|---|---|---|
| `edge` (padrão) | Natural | Sim | `edge-tts` |
| `piper` | Boa | Não | `piper-tts` e uma voz de cerca de 60 MB |
| `system` | Básica | Não | Nada no Windows e no macOS; `espeak-ng` no Linux |
| `command` | A sua | Depende | Seu próprio programa |

### Voz da internet

`voices` lista as disponíveis, como `pt-BR-AntonioNeural` e `pt-BR-ThalitaMultilingualNeural`. O comando
`language` muda as frases, não a voz: escolha uma do mesmo idioma.

### Voz sem internet

```bash
python -m pip install piper-tts
```

Depois rode `/voice-cmc:voice offline`. Ele escolhe uma voz do seu idioma; para usar outra, informe
o nome que está na [página de amostras](https://rhasspy.github.io/piper-samples): `offline pt_BR-cadu-medium`.
Depois de instalada, ela também assume quando a voz da internet falha, se for do idioma das frases.

O `piper-tts` precisa estar no mesmo Python que roda o plugin (primeira linha do `doctor`).
O [Piper](https://github.com/OHF-Voice/piper1-gpl) é um programa separado, sob GPL, e cada voz tem licença própria.

### Seu próprio programa

Qualquer programa que transforme texto em arquivo WAV pode ser a voz. Edite o `config.json`:

```json
{
  "engine": "command",
  "voice": "minha-voz",
  "command": ["meu-tts", "--voz", "{voice}", "--texto", "{text}", "--saida", "{out}"],
  "health_url": "http://127.0.0.1:3900/health",
  "fallback_voice": "pt-BR-AntonioNeural"
}
```

- `{text}`, `{voice}` e `{out}` precisam ser, cada um, um item inteiro da lista.
- O programa tem 180 segundos para gravar o arquivo e deve terminar com código 0.
- `health_url` é opcional: se não responder, o programa é pulado e quem fala é a `fallback_voice`.
- Velocidade e efeito ficam por conta do seu programa.

Só clone uma voz com autorização da pessoa.

## Arquivo de configuração

`~/.claude/voice-cmc/config.json` (no Windows, `%USERPROFILE%\.claude\voice-cmc\config.json`).
Ele aparece na primeira vez que você muda algo.

| Chave | Padrão | Valores |
|---|---|---|
| `enabled` | `true` | `true`, `false` |
| `snooze_until` | `0` | Fim da pausa, em tempo Unix |
| `quiet_hours` | `""` | `"22:00-08:00"` |
| `events` | `{"stop": true, "permission": true}` | Quais avisos falam |
| `language` | `"en"` | `"en"`, `"pt"` |
| `name` | `""` | Seu nome |
| `engine` | `"edge"` | `"edge"`, `"piper"`, `"system"`, `"command"` |
| `voice` | `"en-US-AndrewNeural"` | Código da voz |
| `volume` | `100` | De 0 a 100 |
| `rate` | `0` | De -50 a 100 |
| `effect` | `"none"` | `"none"`, `"butler"` |
| `pronunciations` | `{}` | `{"nginx": "engine x"}` |
| `command` | `[]` | Programa do motor `command` |
| `health_url` | `""` | Endereço consultado antes de rodá-lo |
| `fallback_voice` | `""` | Voz da internet usada se ele falhar |

Variáveis de ambiente:

| Variável | Efeito |
|---|---|
| `VOICE_CMC_HOME` | Outra pasta para ajustes, áudios e histórico |
| `CLAUDE_CONFIG_DIR` | Usada no lugar de `~/.claude`, quando existe |
| `VOICE_CMC_PORT` | Porta fixa para o painel |

## Privacidade e arquivos

- **Motor `edge`:** a frase falada, com o **título da sessão** e o seu nome, vai para o serviço de voz
  da Microsoft.
- **Motores `piper` e `system`:** a frase fica no seu computador.
- **Motor `command`:** depende do seu programa, e a `fallback_voice` usa a internet.
- Não há telemetria. A transcrição da sessão é lida no seu computador, só para achar o título.

Estes arquivos ficam na pasta de ajustes:

| Arquivo | Conteúdo |
|---|---|
| `config.json` | Seus ajustes |
| `voice.log` | As últimas 500 frases faladas |
| `cache/` | Os últimos 200 áudios |
| `models/` | Vozes sem internet |
| `speaking.lock` | Só existe durante a fala |

## Como funciona

```mermaid
flowchart LR
  A[Sessão termina ou pede permissão] --> B[Gancho do Claude Code]
  B --> C{Ligada, sem pausa e fora do silêncio?}
  C -- não --> D[Fica quieta]
  C -- sim --> E[Processo em segundo plano]
  E --> F[Espera a vez de falar]
  F --> G[Gera ou reaproveita o áudio]
  G --> H[Toca]
```

O gancho responde na hora, então o Claude nunca espera a voz. Um arquivo de trava deixa só uma sessão
falar por vez. O lembrete de sessão parada é ignorado, porque só repetiria o "ficou pronta". O título é o
que aparece no app; sem título, a voz fala o nome da pasta.

## Solução de problemas

Comece por `/voice-cmc:voice doctor`, depois `status` e `log`.

| Sintoma | Causa e correção |
|---|---|
| Comando não encontrado | Plugin não carregado: rode `claude plugin list` e reinicie o Claude Code |
| O `test` fala, as sessões não | Abra uma sessão nova; veja no `status` se há pausa, silêncio ou aviso desligado |
| `edge-tts MISSING` | Rode o comando que o `doctor` mostra ou `pipx install edge-tts` |
| `externally-managed-environment` | O sistema bloqueia o `pip`: use `pipx install edge-tts` |
| `player MISSING` | Instale o FFmpeg e reinicie o terminal e o Claude Code |
| "Python não encontrado" no Windows | Instale o Python e desligue o atalho da Microsoft Store em "Aliases de execução do aplicativo" |
| "could not create the audio" | Sem internet ou código de voz errado: tente `voices` ou instale a voz sem internet |
| Fala duas vezes | Há outro gancho de aviso no `settings.json`: remova um |
| Fala o nome da pasta | A sessão ainda não tem título |
| Sotaque de outro idioma | Escolha uma voz do mesmo idioma das frases |
| Palavra errada | Use `pronounce` |
| O painel não abre | Copie o endereço `http://127.0.0.1:...` que ele mostra |
| O painel parou de responder | Ele se encerrou por falta de uso: rode `panel` de novo |

Não resolveu? Abra uma issue com o resultado de `doctor` e `status`, sem dados privados.

## Atualizar e desinstalar

Atualizar:

```bash
claude plugin marketplace update voice-cmc
claude plugin update voice-cmc@voice-cmc
```

Desinstalar:

```bash
claude plugin uninstall voice-cmc@voice-cmc
claude plugin marketplace remove voice-cmc
```

Ajustes, histórico e áudios continuam em `~/.claude/voice-cmc`; apague essa pasta para remover tudo.

## Perguntas frequentes

**Tem custo?** Não. Os avisos não gastam tokens do Claude. Só os comandos digitados no chat gastam,
porque o Claude é quem os executa.

**Funciona no app de computador?** Sim, em sessões locais. Uma sessão na nuvem roda em outro computador, então não é ouvida.

**As frases são gravadas?** Não, cada uma é gerada. Uma frase repetida reaproveita o áudio.

**Fala outro idioma?** As frases vêm em português e inglês. Para acrescentar um, veja o
[CONTRIBUTING](../CONTRIBUTING.md).

**Foi testado no meu sistema?** É usado todo dia no Windows 11. Há código para macOS e Linux, ainda não
testado em máquinas reais: relatos são bem-vindos.
