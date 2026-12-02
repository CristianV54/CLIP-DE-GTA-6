# Criadores

Uma pasta por criador e, dentro, uma por live (ou vídeo) cortada. É o mesmo desenho do Google Drive, onde ficam os vídeos:

```
GTA VI/                                  (Google Drive: os vídeos .mp4 e a legenda .txt de cada corte)
└── CRIADOR/
    └── LIVE/
        ├── NOME DO CORTE.mp4
        └── NOME DO CORTE.txt

criadores/                               (este repositório: só texto, o registro do que foi feito)
└── CRIADOR/
    └── LIVE/
        ├── info.json        dados da live (título, link, duração)
        ├── momentos.json    todos os momentos que a IA achou (início, fim, nota, título, post)
        ├── escolhidos.json  os que viraram corte
        └── legendas/        a legenda do post de cada corte (mesmo nome do vídeo)
```

Nomes de pasta e de arquivo: MAIÚSCULAS, sem acento, curtos e explicando o conteúdo. Nunca "corte 01".

## Quem já foi trabalhado

| Criador | Live | Cortes | Link |
|---|---|---|---|
| FELIPE FARIAS TV | LIVE PRIMEIRA PESSOA 1 | 5 | https://kick.com/felipefariastv/videos/01a233a0-ffd8-76eb-8b73-1e4a3d770c80 |
| FELIPE FARIAS TV | LIVE PRIMEIRA PESSOA 2 | 3 | https://kick.com/felipefariastv/videos/01a22eaf-e4a8-7306-b720-773a90799f04 |
| FELIPE FARIAS TV | LIVE EXPLORANDO O MAPA | 3 | https://kick.com/felipefariastv/videos/01a21b25-b9f8-764c-9a4c-ce3ec06878ce |
| ADELMO | (ainda não cortado) | 0 | material no Drive, ver `ADELMO/README.md` |

Os 14 cortes do FELIPE FARIAS TV foram refeitos na nuvem em 02/12 (títulos novos, recortes, 3 descartados): ficaram 11. No Drive eles
ficam todos juntos em `GTA VI/FELIPE FARIAS TV/`, sem pasta por live (pedido do Cristian). Aqui o registro
continua separado por live, porque os horários de cada corte são de uma live específica.

## Criador novo

1. `fazer NOME --criador "NOME DO CRIADOR" --live "LIVE ASSUNTO"`: os cortes saem em `cortes/CRIADOR/LIVE/`.
2. Os vídeos vão pro Drive em `GTA VI/CRIADOR/LIVE/`.
3. `registrar NOME --para criadores`: copia o registro (info, momentos, escolhidos, legendas) pra cá.
4. Acrescente uma linha na tabela acima.
