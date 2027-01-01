---
name: analisar-canal
description: "Analisa um canal do YouTube pelo link: lista os Shorts ou vídeos, mostra os mais vistos, o que passa da média, o ritmo de postagem e quais vídeos dão crédito a outra pessoa. Use em /analisar-canal, ou quando a pessoa mandar o link de um canal e pedir para analisar, vasculhar ou ver o que funciona nele."
---

# analisar-canal

O programa é o `analisar.py`, na mesma pasta deste SKILL.md. Precisa do yt-dlp (o mesmo da baixar-video). No Mac e no Linux o comando costuma ser `python3`.

1. Rodar: `python "<pasta desta skill>/analisar.py" "LINK DO CANAL"`
   - Padrão: aba Shorts, com detalhes dos 20 mais vistos. Vídeos longos: `--aba videos`. Mais ou menos detalhes: `--top 10`.
   - Canal enorme: `--limite 300` olha só os 300 mais recentes. Avisar a pessoa que foi um recorte.
   - Se a lista do YouTube vier sem visualizações, o programa abre vídeo por vídeo e, sem `--limite`, olha só os 60 mais recentes. Ele avisa na tela; repassar o aviso à pessoa.
2. Ler o `analise.md` que ele cria em `analises/<canal>/`. A lista completa fica em `videos.csv`, na mesma pasta.
3. Responder em português, curto:
   - o que os mais vistos têm em comum (tema, título, duração), citando os vídeos;
   - o que passou muito da mediana, que é o sinal mais útil;
   - quantos dão crédito a alguém;
   - 3 ideias para a pessoa fazer do jeito dela.
4. Se a pessoa quiser a fonte dos clipes, usar a skill `achar-fonte` nos links da lista. Começar por poucos (5), porque cada um leva tempo.

## Regras
- Separar o que é número do que é palpite. O programa vê visualizações, não vê retenção nem ganho.
- O crédito vem da descrição e pode não ser de quem gravou. Dizer isso.
- Se o YouTube bloquear ou pedir login, parar e avisar. Não usar cookies nem senha.
