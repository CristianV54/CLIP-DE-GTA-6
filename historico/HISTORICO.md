# Histórico do Clipper do GTA 6

Registro do que já foi feito, do que deu errado e de como foi ajustado. Serve para quem continuar o trabalho (incluindo o Claude na nuvem) não começar do zero.

Quem pede: Cristian (editor, português do Brasil, não é engenheiro, linguagem direta).
Criador trabalhado até agora: **Felipe Farias TV** (Kick). O próximo criador ainda vai ser passado.

## O que NÃO está aqui

Os vídeos prontos (14 cortes, 1,4 GB) e o trabalho pesado das lives (áudio, transcrição completa, 2,2 GB) ficam só no Mac do Cristian, em `~/clipper-gta6/cortes` e `~/clipper-gta6/trabalho`. O GitHub só tem texto: os momentos escolhidos, as legendas dos posts e a lista de links. A nuvem não enxerga os vídeos.

## As 3 lives já trabalhadas

| Pasta de saída | Live (Kick) | Duração | Cortes |
|---|---|---|---|
| `LIVE PRIMEIRA PESSOA 1` | GTA6 EM PRIMEIRA PESSOA VEM! (id 01a233a0) | 3h04 | 6 |
| `LIVE PRIMEIRA PESSOA 2` | GTA6 EM PRIMEIRA PESSOA VEM! (id 01a22eaf) | 3h12 | 5 |
| `LIVE EXPLORANDO O MAPA` | EXPLORANDO O MAPA DO GTA 6 CHEGA MAIS! (id 01a21b25) | 1h15 | 3 |

As duas primeiras têm o mesmo título, por isso a numeração 1 e 2. Os links estão em `links.json`.

### Os 14 cortes (nome do arquivo)

- LIVE PRIMEIRA PESSOA 1: CORRIDA GANHOU E FICOU A PE, ONLINE DO GTA 6, MISSAO AVIAO AGRICOLA, CORRIDA DE MOTO CAIU PRA 10, PRIMEIRA PESSOA, TIROTEIO COM A POLICIA.
- LIVE PRIMEIRA PESSOA 2: FUGA DA POLICIA DE NOITE, CORRIDA DE RUA COM NITRO, TIROTEIO NOTURNO, FUGA PELOS TELHADOS, TREINO NO CAMPO DE TIRO.
- LIVE EXPLORANDO O MAPA: TENTOU ASSALTAR BAR E DEU RUIM, ESTUDIO DE TATUAGEM, HELICOPTERO SOBRE VICE CITY.

Dentro de `historico/`:
- `momentos/<live>/candidatos.json`: os momentos escolhidos (início, fim, nota, tipo, título, por quê, texto do post).
- `momentos/<live>/escolhidos.json` e `info.json`: o que o programa manteve e os dados da live.
- `cortes/FELIPE FARIAS TV/<live>/<nome>.txt`: a legenda do post de cada corte, com o crédito.

## Como é o corte pronto

- Vertical 1080x1920, 60 fps, x264 preset slow, CRF 14, áudio AAC 256k.
- Câmera do streamer cheia em cima, jogo embaixo.
- Título numa caixa vermelha com texto branco.
- Legenda palavra por palavra (amarela e branca), feita com o modelo `large-v3`.
- Junto de cada `.mp4` vai um `.txt` com a legenda do post e o link da live.

## Como o Cristian quer as coisas

- Cortes separados por criador e por live (pasta `CRIADOR/LIVE`).
- Nome de arquivo curto que explica o conteúdo, nunca "corte 01".
- Maior qualidade possível (por isso 60 fps e CRF 14).
- Legenda: ele assiste e avisa os erros pelo nome do arquivo; corrige-se só a palavra errada.
- Visual: câmera em cima, jogo embaixo, título destacado em vermelho e branco, estilo viral.

## O que deu errado e como foi ajustado

1. **Primeiro corte fraco.** A câmera do streamer saiu mal enquadrada e o título tinha pouco destaque. Ajuste: detecção da moldura da câmera e título em caixa vermelha com texto branco.
2. **Poucos momentos.** A primeira varredura achou poucos cortes. O Cristian apontou corridas e missões que passaram batido. Ajuste: varredura visual da live inteira (folhas de contato de 30 s e de 5 s), porque a transcrição `base` é fraca para falas gritadas e não serve para escolher momento sozinha.
3. **Legenda com muitos erros.** Com o modelo `small`, vários erros. Ajuste: modelo `large-v3`. Ainda erra em trechos de grito ou barulho (exemplos: "NOSSA, VIRA. OXI.", "-SUPPORT NÃO QUASE"), e uma legenda saiu com palavrão (corte do tatuagem). Aberto: o Cristian vai assistir e avisar.
4. **Qualidade baixa.** Saía 30 fps com CRF 19. Ajuste: 60 fps, CRF 14, preset slow, áudio 256k. O fallback de download também subiu (CRF 12, áudio 256k). Observação: a live do Kick tem fonte máxima 1080p60; a versão de 360p serve só para olhar as folhas de contato.
5. **Duas lives com o mesmo título misturadas.** O programa reaproveitou a pasta de trabalho da primeira e sobrescreveu os dados. Ajuste: separei as pastas, restaurei os dados e corrigi `scripts/ouvir.py` para criar uma pasta própria (sufixo com o início do id) quando o título repete.
6. **Áudio corrompido.** O áudio de duas lives veio com duração errada (4h43 e 12h no lugar de 1h15 e 3h12) e o `ffmpeg` falhou ao converter para 16k. Ajuste: apagar o áudio gerado e baixar de novo, sem outras tarefas em paralelo. Causa exata não descoberta.
7. **`ffmpeg` do Homebrew sem os filtros `ass` e `drawtext`.** Ajuste: `comum.py` usa o `static_ffmpeg` quando o `ffmpeg` do sistema não tem o filtro `ass`; para folhas com horário na imagem também se usou o `static_ffmpeg`.
8. **Corte da corrida terminava antes do "1º".** Ajuste: janela deslocada e corte remontado.
9. **Mover cortes depois de remontar.** Se um corte for remontado, o programa recria `cortes/<slug>/corte_NN` e é preciso renomear e mover de novo para a pasta do criador.
10. **Instalador apontava para o repositório de outra pessoa** (`davixavier-coder/skill-clips`). Ajuste: links trocados para `CristianV54/CLIP-DE-GTA-6` (branch `trocar-links-instalador`).

## O que NÃO foi conferido

- Os cortes inteiros em movimento: foram olhados só quadros soltos de cada um.
- As legendas das 2 lives mais novas além de quadros amostrados.
- A escolha dos momentos foi feita pela imagem, sem ouvir o que o streamer fala. Alguns (tatuagem, helicóptero, campo de tiro) podem ter pouca fala engraçada.
- O revisor independente (`revisor-rigoroso`) não foi rodado.
- O título "AVIÃO AGRÍCOLA" cobre um pouco do topo do jogo.
- A nuvem nunca rodou o clipper de ponta a ponta (baixar live, transcrever, renderizar). Só se testou a montagem com vídeo sintético.

## Pendências

- Cristian assiste os cortes e avisa os erros de legenda por nome de arquivo.
- Próximo criador (ele vai passar). Pasta própria com o nome do criador, uma subpasta por live.
- Lives longas (5 a 12 h) de outros criadores no YouTube (Gameplayrj, Cellbit, Cross, Loochy, shreeman) ainda não foram processadas.
- Créditos: o código original veio de outro autor e o repositório não tem arquivo de licença.
