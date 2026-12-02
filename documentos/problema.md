# O problema

Este documento apresenta o problema, as perguntas e as hipóteses do projeto. 

## Contexto

Em Natal, a rede cicloviária é pequena e fragmentada. Quem pedala até a UFRN, até a praia ou até o trabalho escolhe entre dois caminhos ruins: o mais curto, que costuma passar por avenidas de tráfego intenso, ou um caminho mais tranquilo, que pode ser bem mais longo.

O projeto mede esse custo e propõe onde investir para reduzi-lo.

## Perguntas

**Parte 1. Diagnóstico**

> Quanto custa, em metros a mais, pedalar com segurança em Natal, e onde esse custo é maior?

**Parte 2. Intervenção**

> Qual o menor conjunto de trechos novos de ciclofaixa que conecta a rede cicloviária existente, e quanto ele reduz o desvio seguro?

## Quem decide e quem se beneficia

- **Quem decide:** a prefeitura (SEMOB), no planejamento cicloviário.
- **Quem se beneficia:** quem pedala até a UFRN e pela cidade.

## Principal Indicador: fator de desvio seguro

Para um par origem-destino:

```
fator de desvio = distância da rota mais segura / distância da rota mais curta
```

- Fator 1,00: a rota mais curta já é a mais segura.
- Fator 1,30: pedalar com segurança custa 30% a mais de distância.
- Fator alto em um bairro indica que ele não tem alternativa segura para chegar aos polos.

A rota UFRN → Ponta Negra é usada como exemplo de abertura na página e no vídeo. O escopo é o conjunto de pares bairro-polo, não uma rota isolada.

## Hipóteses

Uma hipótese para cada parte do projeto. Os limiares entre colchetes são proposta, a decidir pela equipe antes de calcular as rotas.

**Desvio alto:** fator de desvio acima de **[1,2]**, ou seja, a rota segura é pelo menos 20% mais longa que a mais curta. Numa viagem de 5 km, 20% a mais são 1 km, cerca de 4 minutos pedalando: um custo que o ciclista percebe e que pode fazê-lo desistir da rota segura.

- **H1. Diagnóstico: pedalar com segurança custa caro em boa parte da cidade.**
  *Refutada se* menos de **[1/4]** dos bairros (5 de 21) tiver desvio alto até a UFRN.
- **H2. Algoritmo: o A\* encontra a mesma rota que o Dijkstra visitando menos da metade dos nós.**
  *Refutada se,* na mediana dos pares bairro-polo, o A\* visitar metade ou mais dos nós que o Dijkstra visita. O custo da rota tem que ser sempre igual nos dois; se não for, é erro de implementação.
- **H3. Intervenção: a rede proposta pelo Kruskal resolve boa parte do problema.**
  *Refutada se* o número de bairros com desvio alto não cair pelo menos **[pela metade]** com a rede proposta.

Os gargalos (trechos que aparecem em muitas rotas seguras) são analisados no notebook 03 como resultado descritivo, não como hipótese.

## Fora do escopo

Iluminação, volume real de tráfego, horário, elevação e dados de acidentes. Se forem encontrados dados abertos de sinistros, eles serão usados só como validação.
