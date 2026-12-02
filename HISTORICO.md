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

As duas primeiras têm o mesmo título, por isso a numeração 1 e 2. Os links estão em `criadores/README.md`.

### Os 14 cortes (nome do arquivo)

- LIVE PRIMEIRA PESSOA 1: CORRIDA GANHOU E FICOU A PE, ONLINE DO GTA 6, MISSAO AVIAO AGRICOLA, CORRIDA DE MOTO CAIU PRA 10, PRIMEIRA PESSOA, TIROTEIO COM A POLICIA.
- LIVE PRIMEIRA PESSOA 2: FUGA DA POLICIA DE NOITE, CORRIDA DE RUA COM NITRO, TIROTEIO NOTURNO, FUGA PELOS TELHADOS, TREINO NO CAMPO DE TIRO.
- LIVE EXPLORANDO O MAPA: TENTOU ASSALTAR BAR E DEU RUIM, ESTUDIO DE TATUAGEM, HELICOPTERO SOBRE VICE CITY.

Dentro de `criadores/FELIPE FARIAS TV/<LIVE>/` (organização explicada em `criadores/README.md`):
- `momentos.json`: os momentos escolhidos (início, fim, nota, tipo, título, por quê, texto do post).
- `escolhidos.json` e `info.json`: o que o programa manteve e os dados da live.
- `legendas/<NOME>.txt`: a legenda do post de cada corte, com o crédito.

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

## Ajustes que viraram código (02/12/2026)

O que antes era feito na mão no Mac agora o programa faz sozinho:

- **Legenda `large-v3` por padrão** (`fazer`). Baixa uns 3 GB no primeiro corte. Se o computador não aguentar, cai
  sozinho pro `small` e avisa. Pra forçar o leve: `fazer NOME --modelo small`.
- **Saída `cortes/CRIADOR/LIVE/NOME DO CORTE.mp4`**. O nome vem do campo `arquivo` que a IA escreve (ou do título).
  Pastas com outro nome: `fazer NOME --criador "FELIPE FARIAS TV" --live "LIVE PRIMEIRA PESSOA 1"`. Remontar ou
  renomear não exige mover nada na mão (resolve o item 9). Duas lives com o mesmo título ganham "2" no fim.
- **Pasta de trabalho de cada corte pelo horário**, não pela posição: tirar um momento da lista não faz os outros
  serem baixados e montados de novo.
- **Comando `folhas`**: folhas de contato com o horário em cada quadro (live inteira a cada 30 s, ou um pedaço a
  cada 5 s). Baixa uma versão leve (360p) uma vez só. É a varredura visual do item 2.
- **Conferência do áudio** (item 6): depois de baixar, compara a duração do áudio com a da live. Se não bater (ou
  o ffmpeg não abrir), apaga e baixa de novo uma vez; se repetir, para com aviso claro.
- **Régua mais dura na SKILL.md**: nota mínima 70, título de até 45 letras com gancho (não descrição), escrever uns
  2 momentos a mais. O `escolher` avisa (ATENÇÃO) quando algo fura a régua.

Os cortes antigos do Felipe, que estão no Mac e foram organizados na mão, não são mexidos pelo programa.

## Organização para vários criadores (02/12/2026)

- Vídeos: Google Drive, pasta `GTA VI/CRIADOR/LIVE/` (o Cristian já tinha criado `GTA VI/ADELMO`).
- Registro em texto: `criadores/CRIADOR/LIVE/` neste repositório (antes era `historico/`).
- Na nuvem, o Claude corta, sobe os vídeos pro Drive e grava o registro aqui.
- Próximo criador: ADELMO (material já no Drive: um vídeo de 981 MB e 3 capas).

## Os 14 cortes do Felipe refeitos e conferidos na nuvem (02/12/2026)

Refeitos com os mesmos horários, legenda `large-v3`. Todos: 1080x1920, 60 fps, câmera bem enquadrada, no segundo
certo (conferido contra a lista da live sem anúncio). O que a conferência achou:

| Corte | Achado |
|---|---|
| TENTOU ASSALTAR BAR E DEU RUIM | ~35 s sem fala no começo; termina no meio da frase |
| ESTUDIO DE TATUAGEM | "CARALHO" na legenda; palavras estranhas ("VITORES", "CARPENTINHO", "DADOS DESFIADOS") |
| HELICOPTERO SOBRE VICE CITY | ok; um erro: "RECÓPTERO" |
| CORRIDA GANHOU E FICOU A PE | ok, história fecha sozinha |
| ONLINE DO GTA 6 | "FODA", "PORRA", "CARALHO" na legenda; termina no meio da frase |
| MISSAO AVIAO AGRICOLA | imagem é do avião, mas a fala é outra história (bateu o carro na garagem) |
| CORRIDA DE MOTO CAIU PRA 10 | ok ("o vento me derrubou", "fui derrubado numa reta") |
| PRIMEIRA PESSOA | ok, opinião clara sobre a primeira pessoa |
| TIROTEIO COM A POLICIA | "CACETE" na legenda; pouca fala |
| FUGA DA POLICIA DE NOITE | ok; erro: "ADURECER" |
| CORRIDA DE RUA COM NITRO | chega em 1º na imagem, mas reclama que "foi roubado"; título melhor: foi roubado e ganhou mesmo assim |
| TIROTEIO NOTURNO | fala pouco ligada ao tiroteio; termina no meio da frase |
| FUGA PELOS TELHADOS | ok, bastante fala |
| TREINO NO CAMPO DE TIRO | fala é só contagem ("UM, DOIS, TRÊS…"); fraco |

**Descoberta: anúncio do Kick.** O Kick às vezes cola um anúncio de 30 s no começo da lista da live. Era a causa
dos downloads que travavam, saíam vazios e do áudio com duração errada (item 6). O programa agora tira o anúncio.

## Revisão final do Felipe (02/12/2026)

Pedido do Cristian depois da revisão: tudo aplicado.
- Descartados: TIROTEIO COM A POLICIA, TIROTEIO NOTURNO, TREINO NO CAMPO DE TIRO. Ficaram 11.
- Títulos novos (gancho em vez de descrição, sem "NO GTA 6"): ver `criadores/FELIPE FARIAS TV/*/escolhidos.json`.
- Recortes: BAR começa 20 s antes da morte e termina em "Boa pergunta, né?" (43 s); ONLINE só a opinião (23 s);
  MOTO sem os silêncios das pontas (49 s); FUGA DA POLÍCIA sem os 6 s finais (53 s).
- Visual novo: título maior em cima da câmera (não cobre o jogo), palavrão escondido (C*RALHO).
- Drive: o conector só aceita arquivos de até 10 MB vindos da nuvem. As legendas (.txt) foram pro Drive
  (`GTA VI/FELIPE FARIAS TV`); os vídeos (25 a 109 MB) foram mandados pelo chat pro Cristian subir.
- Erros de palavra que continuam na legenda: "VITORES", "CARPENTINHO" (tatuagem), "RECÓPTERO" (helicóptero).

## Pendências

- Cristian assiste os cortes e avisa os erros de legenda por nome de arquivo.
- Próximo criador (ele vai passar). Pasta própria com o nome do criador, uma subpasta por live.
- Lives longas (5 a 12 h) de outros criadores no YouTube (Gameplayrj, Cellbit, Cross, Loochy, shreeman) ainda não foram processadas.
- Créditos: o código original veio de outro autor e o repositório não tem arquivo de licença.
- Corrigir só a palavra errada da legenda sem refazer o corte: o programa ainda não tem esse comando.
- Subir vídeo grande pro Drive direto da nuvem: o conector limita a 10 MB.
- Testar as mudanças de 02/12 numa live de verdade no Mac (na nuvem só foram testadas com vídeo sintético).
