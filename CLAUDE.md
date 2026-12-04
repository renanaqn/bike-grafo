# CLAUDE.md

Projeto final de AED II (DCA/UFRN): segurança de quem pedala em Natal, com Dijkstra, A\* e Kruskal. O problema está em [documentos/problema.md](documentos/problema.md) e a modelagem em [documentos/modelagem.md](documentos/modelagem.md). Leia antes de propor qualquer coisa.

## Como trabalhamos (método Akita)

- **A equipe decide o quê, o Claude propõe o como.** Em dúvida de escopo ou de modelagem, pergunte. Não decida sozinho.
- **Passos pequenos.** Uma mudança por vez, que rode e possa ser commitada. Nada de reescrever vários arquivos de uma vez.
- **Simples primeiro.** Sem abstrações, classes ou opções que ninguém pediu. Se a solução cresceu, avise e proponha uma mais simples.
- **Verifique antes de dizer que funciona.** Rode o script ou a célula e mostre o resultado. Conferências do projeto: Dijkstra e A\* dão o mesmo custo; o Kruskal próprio dá o mesmo peso que `networkx.minimum_spanning_tree`.
- **Não mude comportamento sem dizer.** Toda mudança que altera um resultado (risco, α, área, polos) vai para a tabela de decisões de `documentos/modelagem.md`.
- **A equipe precisa explicar tudo no vídeo.** Código que ninguém entende não entra. Ao entregar código, explique em poucas linhas o que ele faz e por quê.
- **Commit só quando pedirem.** Antes, mostre o `git diff` e confira que não há dados grandes nem segredos.

## Revisão

Ao revisar código ou notebook, procure nesta ordem:

1. Erro de algoritmo: heurística do A\* inadmissível (custo de aresta menor que o comprimento), aresta errada escolhida no MultiDiGraph (usar a de menor peso), union-find sem os fragmentos já unidos.
2. Resultado que não bate: distância segura menor que a curta, fator de desvio menor que 1, rota vazia.
3. Violação das convenções abaixo.
4. Clareza: nomes, comentários, se a equipe consegue explicar.

Aponte o problema com arquivo e linha, diga por que está errado e sugira a correção. Não corrija sem pedir.

## Branches e pull requests

- **Nada direto na `main`.** Cada issue tem sua branch, criada a partir da `main` atualizada: `tipo/descricao` (ex.: `feat/dijkstra-astar`, `docs/readme`).
- **Commits** no padrão `tipo: descrição` em português (`feat`, `fix`, `docs`, `refactor`), um assunto por commit.
- **Um PR por issue,** pequeno o bastante para o colega revisar de uma vez. O corpo do PR tem:
  - o que muda e por quê, em poucas linhas;
  - como conferir: o comando ou a célula que roda e o resultado esperado;
  - decisões alteradas (e a linha correspondente em `documentos/modelagem.md`);
  - `closes #n`.
- **Revisão cruzada:** quem não escreveu revisa e aprova. Ninguém faz merge do próprio PR sem aprovação.
- **O Claude prepara, a equipe decide:** ele pode criar a branch, sugerir o título e o corpo do PR e revisar um PR seguindo a seção acima, mas não faz push sem pedirem e nunca faz merge.

## Página web (docs/)

- GitHub Pages, só arquivos estáticos: HTML, JS, CSS e GeoJSON/JSON pré-calculados em `docs/data/`. Nada de servidor nem build.
- Leaflet, carregado de CDN com versão fixa. JavaScript puro, sem framework.
- Prioridade: (1) malha colorida pelo risco, (2) clicar no bairro e ver rota curta e segura até um polo, (3) bairros coloridos pelo fator de desvio, (4) controle de α, (5) Dijkstra × A\* com nós visitados, (6) botão da rede proposta.
- Tem que funcionar no celular e com o arquivo aberto localmente (`python -m http.server` na pasta `docs/`).
- Textos da página em português, curtos, explicando o que o visitante está vendo.

## Convenções

- `src/ciclo/` é biblioteca: funções que recebem e devolvem dados, sem prints, gráficos ou caminhos fixos.
- `scripts/` decidem o que rodar e gravam em `data/processed/` e `docs/data/`. Notebooks analisam e chamam `src/`.
- Seeds fixas em qualquer amostragem. Versões fixas no `requirements.txt`.
- Português em código, comentários e textos. Não usar travessão (—). Títulos simples, sem frases de efeito.