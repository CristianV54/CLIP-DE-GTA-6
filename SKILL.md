---
name: clipper-gta6
description: Clipper do GTA 6 — transforma lives longas de streamers (YouTube, Twitch ou Kick) em cortes verticais prontos pra postar, com a câmera do streamer em cima, o jogo embaixo, título de gancho, legenda palavra por palavra e a legenda do post com hashtags. Use quando a pessoa disser "monta o clipper do GTA 6", "instala essa skill", "corta essa live", "faz cortes dessa live", "acha as maiores lives de GTA 6 de hoje e corta", ou colar um link de live pedindo cortes.
---

# Clipper do GTA 6

Você (a IA) faz só uma parte do trabalho: **ler os trechos quentes da live e escolher os momentos**. Todo o resto
(baixar, escutar, achar a câmera, montar o vídeo e a legenda) é feito pelos scripts, no computador da pessoa.

Fale com a pessoa em português simples, uma frase por vez, sem jargão. Ela não é programadora.

## Regras que evitam travar

1. **Sempre o atalho.** Depois de instalado, todo comando é:
   - Mac / Linux / Git Bash: `~/clipper-gta6/clip COMANDO`
   - Windows PowerShell: `& "$HOME\clipper-gta6\clip.cmd" COMANDO`
   Se o atalho não existir, instale (passo 0). Não procure Python, não crie ambiente, não instale pacote na mão.
2. **"AINDA TRABALHANDO" não é erro.** O trabalho pesado roda sozinho em segundo plano. Diga à pessoa em que
   ponto está (a porcentagem que apareceu) e rode **o mesmo comando de novo**. Nada recomeça do zero.
   Se o comando for cortado por tempo, também é só rodar de novo.
3. **Mensagem com "NÃO DÁ PRA BAIXAR" ou "AINDA ESTÁ AO VIVO"**: repita pra pessoa com essas palavras (é trava do
   site, não do clipper) e ofereça outra live (`buscar`). Nunca diga "o YouTube não deixa baixar".
4. Não tente baixar vídeo, ler site ou escrever script por conta própria. Tudo que precisa está nos comandos abaixo.
5. Se você não conseguir escrever o arquivo de momentos depois de 2 tentativas, use o modo automático:
   `escolher NOME --auto --manter N` e depois `fazer NOME`.

## 0. "Instala essa skill" / "atualiza a skill" / "monta o clipper do GTA 6"

Rode **um comando só** (baixa a skill, arruma o Python sozinho se faltar e instala tudo; pode levar uns minutos):

- Mac/Linux: `curl -fsSL https://raw.githubusercontent.com/CristianV54/CLIP-DE-GTA-6/main/instalar.sh | bash`
- Windows (PowerShell): `irm https://raw.githubusercontent.com/CristianV54/CLIP-DE-GTA-6/main/instalar.ps1 | iex`

Quando aparecer **TUDO PRONTO**, diga: "Pronto, o clipper tá instalado. É só me mandar o link de uma live (YouTube,
Twitch ou Kick) ou pedir as maiores lives de GTA 6 de hoje."
Se der erro, rode o mesmo comando de novo uma vez. Se repetir, mostre à pessoa a última linha do erro.

## 1. "Acha as maiores lives de GTA 6 de hoje"

`buscar` (padrão: 7 lives, só as que já acabaram e dá pra baixar). Mostre a lista (título, canal, duração, views)
e pergunte quais cortar, ou corte a primeira se a pessoa já pediu pra cortar direto.

## 2. "Corta essa live" / "faz 5 cortes dessa live"

Número de cortes: o que a pessoa pediu (sem número = 3).

### 2.1 Preparar
`preparar LINK`. Baixa só o áudio, escuta a live inteira e separa os **trechos mais quentes** (gritos, chat
acelerado, reações) em `candidatos.txt`. Live longa demora: siga a regra 2 até aparecer **PRONTO PRA ESCOLHER**.
Se a live não for em português nem em inglês, passe `--idioma` (ex.: `--idioma es`).

### 2.2 Escolher os momentos (esta é a sua parte)
Leia **só** `~/clipper-gta6/trabalho/NOME/candidatos.txt` (o caminho aparece no fim do `preparar`) e escreva
`~/clipper-gta6/trabalho/NOME/momentos/candidatos.json`. Escreva uns 2 momentos a mais do que a pessoa pediu.

Cada linha é `[hh:mm:ss] fala`. As marcas ajudam:
- `[ALTO +12dB]`: o streamer ficou muito mais alto que o normal ali (grito, surto, susto).
- `[CHAT 3.1x]`: o chat andou 3 vezes mais rápido que o normal, alguma coisa aconteceu.
Marca sozinha não é momento. Confirme pela fala.

**O que vale um corte** (o que as pessoas compartilham):
- primeira reação a algo do jogo (ver o mapa, um personagem, um gráfico pela primeira vez)
- descoberta absurda ou detalhe que ninguém tinha visto
- surto, grito, raiva, susto
- falha engraçada, bug, morte ridícula
- opinião forte ou polêmica ("isso aqui tá pior que o GTA 5")
- história ou piada que fecha sozinha

**Seja rigoroso. Jogue fora:**
- o que precisa de contexto de antes pra fazer sentido
- o que começa com enrolação ("é…", "então…", "tipo assim", "voltando…", "uh, so yeah")
- leitura de doação, propaganda, conversa sobre a própria live, pausa, tela de carregamento
- fala picada ou que a transcrição não deixa entender

**Nota de 0 a 100.** 90+ = qualquer pessoa para de rolar o feed. 70–89 = bom. **Abaixo de 70, nem escreva.**
Nem todo trecho tem momento bom: não invente pra encher. Se não der o número pedido com nota 70+, entregue menos
cortes e diga isso à pessoa (melhor 3 bons que 5 fracos), ou procure mais pelas folhas de contato (2.2b).
Dê a nota pelo que o streamer **fala e faz**, não só pela imagem: corte bonito sem reação não viraliza.

**Duração:** de 20 a 60 segundos. Comece 1–2 segundos antes da frase ou do grito que prende (nunca no meio de uma
palavra) e termine logo depois da reação/conclusão.

Formato de `momentos/candidatos.json`:

```json
[
  {
    "inicio": "01:12:03",
    "fim": "01:12:41",
    "nota": 88,
    "tipo": "primeira reação",
    "titulo": "ELE NÃO ACREDITOU NO TAMANHO DO MAPA",
    "arquivo": "TAMANHO DO MAPA",
    "porque": "grita ao ver o mapa inteiro; fecha sozinho sem precisar de contexto",
    "post": "O tamanho do mapa do GTA 6 deixou ele sem palavras 😳 #gta6 #gtavi #gta #cortes #streamer"
  }
]
```

- `titulo`: o gancho que vai escrito no vídeo. **No máximo 45 letras** (mais que isso quebra em duas linhas e cobre
  o jogo), em MAIÚSCULAS, na língua da live, sem spoiler do final. Use o nome ou apelido do streamer quando ajudar.
  Gancho é **reação ou curiosidade**, não descrição da cena:
  - ruim: "O GTA 6 TEM MISSÃO DE AVIÃO AGRÍCOLA" (descreve)
  - bom: "ELE NÃO ACREDITOU NO POUSO DESSE AVIÃO" (dá vontade de ver o que aconteceu)
- `arquivo`: nome curto do arquivo, que explica o conteúdo (ex.: "CORRIDA DE MOTO CAIU PRA 10"). Nunca "corte 01".
  Sem ele, o arquivo leva o nome do título.
- `post`: legenda do post, 1–2 frases + 4 a 6 hashtags (sempre `#gta6`).

Se a pessoa quiser os melhores da live INTEIRA (mais lento), leia também os `blocos/bloco_NN.txt` e escreva
`momentos/bloco_NN.json` no mesmo formato.

### 2.2b Folhas de contato (se você consegue ver imagens)
A transcrição perde muita coisa boa: corrida, missão, perseguição, lugar novo do mapa, fala gritada que ela não
entende. Na live do Felipe, várias corridas e missões só apareceram assim. Por isso, quando você consegue ver imagem:

1. `folhas NOME`: a live inteira, um quadro a cada 30 s, com o horário escrito em cada quadro (30 por folha).
   Baixa uma versão leve do vídeo uma vez só; siga a regra 2. Olhe as folhas e anote os horários que parecem
   corrida, missão, ação ou lugar novo.
2. Pra cada horário bom, confira a fala em `blocos/bloco_NN.txt` (o streamer reagiu?) e, pra acertar o começo e o
   fim, `folhas NOME --de 01:12:00 --ate 01:15:00 --a-cada 5`.
3. Escreva esses momentos em `momentos/folhas.json` (mesmo formato) e siga pro 2.3.

Se você não consegue ver imagem, pule este passo.

### 2.3 Ficar com os melhores
`escolher NOME --manter N` (N = quantos cortes a pessoa pediu). Ele aceita o JSON mesmo com pequenos erros, junta
tudo, ordena pela nota e tira os que se sobrepõem. Conte: "Achei N momentos e fiquei com os melhores: …".
Se aparecer **ATENÇÃO** (título longo, nota baixa, poucos momentos), arrume o `momentos/*.json` e rode `escolher`
de novo antes de fazer.

### 2.4 Montar os cortes
`fazer NOME`. Baixa só os segundos escolhidos, acha a câmera do streamer e monta o vídeo 1080×1920, 60 fps: câmera
em cima, jogo embaixo, título de gancho, legenda palavra por palavra (modelo `large-v3`, que erra bem menos em fala
gritada; na primeira vez ele baixa uns 3 GB). Sem câmera, usa o jogo inteiro com fundo desfocado.
Siga a regra 2 até aparecer **CORTES PRONTOS**. Em PC fraco ou com pouca memória: `fazer NOME --modelo small`.
O título sai o maior possível, em cima da câmera (sem cobrir o jogo): título curto fica numa linha só e maior.
Palavrão sai escondido na legenda (C*RALHO, o áudio não muda); pra deixar escrito: `fazer NOME --palavrao`.

Saída: uma pasta por criador e uma por live, um arquivo por corte com nome que explica o conteúdo:
`~/clipper-gta6/cortes/FELIPE FARIAS TV/LIVE PRIMEIRA PESSOA 1/CORRIDA DE MOTO CAIU PRA 10.mp4` + o `.txt` do lado
(legenda do post + crédito da live). O `fazer` mostra o caminho certo logo no começo.
- O nome da pasta do criador vem do canal e o da live vem do título. Pra escolher outro nome:
  `fazer NOME --criador "FELIPE FARIAS TV" --live "LIVE PRIMEIRA PESSOA 1"` (os cortes prontos só mudam de lugar,
  não são refeitos). Duas lives com o mesmo título ganham "2" no fim sozinhas.
- Refazer um corte não muda o nome nem a pasta: não precisa mover nada na mão.

Diga onde estão e que é só postar. Abra a pasta pra pessoa com o caminho que o `fazer` mostrou: no Mac
`open "CAMINHO"`, no Windows `explorer "CAMINHO"`.

### 2.5 Guardar (vários criadores)
Tudo segue o mesmo desenho: **CRIADOR / LIVE / NOME DO CORTE**. Use o nome do criador que a pessoa usa (ex.: a
pasta do Drive dela) com `--criador` no `fazer`.
- Se o Google Drive estiver conectado: suba cada `.mp4` e o `.txt` do lado pra `GTA VI/CRIADOR/LIVE/` no Drive
  (crie as pastas que faltarem; não mexa no que a pessoa já tinha lá).
- Se estiver trabalhando dentro do repositório do clipper: `registrar NOME --para criadores` guarda o registro em
  texto (momentos, escolhidos, legendas) em `criadores/CRIADOR/LIVE/` e acrescente a live na tabela de
  `criadores/README.md`.

## Tudo automático (IA com dificuldade ou pessoa com pressa)
`automatico LINK --quantos N` faz preparar + escolher + fazer sozinho, pelos trechos mais quentes. Os títulos ficam
mais simples (a frase mais forte do trecho). Siga a regra 2.

## Várias lives
Rode `preparar` com um link por vez (cada um até ficar PRONTO PRA ESCOLHER), depois escolher e fazer pra cada uma.

## Problemas comuns
- `status` mostra em que passo cada live está e o que está rodando agora.
- Momento ruim: apague-o do `momentos/candidatos.json`, rode `escolher` de novo e `fazer` (só refaz o que mudou e
  apaga o corte que saiu da lista).
- Erro de legenda numa palavra: a pessoa avisa pelo nome do arquivo. Hoje a legenda não é editável pelo clipper: diga
  isso e, se o erro for grave, troque o momento ou o título.
- "O ÁUDIO DESSA LIVE VEIO ESTRAGADO": o download veio com a duração errada duas vezes. Peça pra fechar outros
  downloads e rode o mesmo comando de novo.
- Erro de download que não seja trava do site: `instalar` (atualiza o baixador) e o mesmo comando de novo.
- Demorando muito: no modo de graça o computador da pessoa faz tudo. Explique isso, é normal em PC mais simples.

## Respeito aos streamers
Corte só de streamers que permitem cortes (muitos têm canal oficial de cortes e liberam). O `.txt` de cada corte já
traz o crédito com o link da live: mantenha na postagem.
