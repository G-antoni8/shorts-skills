---
name: achar-fonte
description: "Acha de onde veio o clipe de um Short ou vídeo repostado: procura uma versão completa e limpa (sem texto, tarja ou logo por cima) e confere se é o mesmo vídeo comparando os quadros. Use em /achar-fonte, ou quando a pessoa mandar um vídeo e pedir a fonte, o original, o vídeo completo ou a versão sem texto."
---

# achar-fonte

Objetivo: a versão **mais completa e mais limpa** do clipe. Não precisa ser de quem gravou, mas se o autor aparecer, anotar.

O programa é o `fonte.py`, na mesma pasta deste SKILL.md. No Mac e no Linux o comando costuma ser `python3`. Na primeira vez: `python "<pasta>/fonte.py" checar`. Se faltar algo, mostrar o que é e só instalar com o ok da pessoa.

## Passos

1. **Preparar**: `python "<pasta>/fonte.py" preparar "LINK ou arquivo"`
   Cria `fontes/<id>/` com `quadros/`, `folha.jpg` (todos os quadros juntos) e `pistas.md` (título, descrição, créditos e links de busca).
2. **Olhar** a `folha.jpg` e ler o `pistas.md`. Anotar o que aparece (animal, lugar, ação, roupa, placa) e qualquer @ ou marca d'água na imagem. Se houver cortes para cenas diferentes, são vários clipes: tratar cada um como uma busca.
3. **Procurar**, nesta ordem, até ter uns 3 a 6 candidatos:
   1. O @ do crédito ou da marca d'água: abrir o perfil e procurar o clipe.
   2. Busca por imagem. Com um navegador disponível, abrir os links do `pistas.md` ou enviar um quadro de `quadros/` ao Google Lens e ao Yandex. Escolher quadros nítidos e, se houver texto por cima, recortar só a parte limpa. Sem navegador, pedir à pessoa para abrir os links e mandar os resultados.
   3. Busca por texto: `python "<pasta>/fonte.py" buscar "descrição curta" "short description in english"` lista vídeos do YouTube. Usar também a busca na web. Tentar o idioma do lugar onde o clipe parece ter sido gravado.
   Preferir o que for mais antigo, mais longo, com perfil de autor, santuário ou zoológico.
4. **Conferir**: `python "<pasta>/fonte.py" comparar "fontes/<id>" "LINK1" "LINK2" ...`
   Diz se é o mesmo clipe, em que segundo ele começa, se o candidato é mais longo, se mostra mais da imagem e se tem tarjas. Salva uma folha de quadros de cada um.
5. **Olhar a folha de cada candidato que bateu.** O programa não enxerga texto nem logo: quem decide se está limpo é você, olhando. Descartar os que têm texto, legenda, moldura ou logo por cima.
6. **Responder** com o link do melhor e uma linha para cada ponto: limpo ou não, duração, a partir de que segundo está o trecho, de quem é a postagem e a certeza. Se só houver versão com texto, dizer isso e mostrar a menos ruim. Se nada bater, dizer "não achei".
7. Se a pessoa quiser o arquivo, usar a skill `baixar-video` com o link escolhido.

## Certeza
- **Fonte limpa**: os quadros batem e a folha não tem nada por cima.
- **Mesmo clipe, com algo na tela**: os quadros batem, mas não está limpo.
- **Provável**: parece o mesmo, mas não deu para comparar (login, vídeo fora do ar).
- **Não achei**.
Nunca chamar de "original" só porque bateu: isso prova que é o mesmo vídeo, não quem gravou.

## Regras
- Não apagar marca d'água, logo ou nome do autor de um vídeo. A ideia é achar a versão limpa que já existe.
- Achar a fonte não dá direito de repostar. Dizer de quem é a postagem, para a pessoa pedir permissão.
- Captcha, bloqueio ou pedido de login: parar naquele site e tentar outro. Não usar cookies nem senha.
- Não insistir sem fim: depois de umas 8 buscas sem resultado, dizer o que tentou e parar.
