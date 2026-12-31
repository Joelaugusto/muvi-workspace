# Proposta: pino no destino e validação da distância à estrada

Estado: **implementada em 31/12/2026** no ramo `destino-no-mapa` dos três repositórios, com os quatro valores de «Decisões confirmadas». As regras em vigor estão em [Distâncias por estrada](modulo-transportador.md#distâncias-por-estrada-iva-e-comissão).

## Problema

O preço do transporte já usa quilómetros por estrada, calculados pelo OSRM próprio ([regras actuais](modulo-transportador.md#distâncias-por-estrada-iva-e-comissão)). O ponto de destino é que falha:

- **Os endereços guardados não têm coordenadas.** O checkout procura uma das 11 referências provinciais com a mesma província e cidade. Sem correspondência, o comprador escolhe uma à mão. Uma entrega em Boane pode ser cotada até ao centro da Matola.
- **Um endereço personalizado não tem ponto nenhum.** As alternativas são o GPS, que só serve a quem está no local da entrega, ou escrever a latitude e a longitude.
- **Um ponto errado é aceite.** O OSRM encosta qualquer ponto à estrada mais próxima, por mais longe que esteja, e a API ignora esse desvio. Um destino no mar, a 54,6 km da estrada, recebeu uma rota de 705 km.

## Objectivo

O comprador marca no mapa onde quer receber, o preço usa esse ponto, e um ponto longe de qualquer estrada é recusado com uma explicação.

Fica fora desta entrega:

- ponto de recolha exacto e privado do vendedor;
- pesquisa de moradas por texto;
- tempo estimado de viagem;
- mostrar o pino ou a rota ao vendedor, ao transportador ou ao motorista.

## Abordagens

| Abordagem | Vantagem | Custo |
|---|---|---|
| **A. Mapa a pedido, com MapLibre e OpenFreeMap (recomendada)** | Sem chave nem custo por utilização; carrega só quando o comprador o abre | Depende de um serviço público sem garantia de disponibilidade |
| B. O mesmo mapa, com os mosaicos alojados por nós | Nenhum pedido a terceiros | Mais um serviço e ficheiros para manter e actualizar |
| C. Sem mapa: mais localidades na lista | Mais simples | Continua a dar o centro da localidade, não o local da entrega |

A escolha é A. O endereço do estilo é configurável, por isso passar para B não muda a interface.

## O que o comprador vê

O mapa aparece no selector de endereço, partilhado pela compra directa, pelo carrinho e pela aceitação de propostas.

```text
Como quer indicar o endereço?  [ Personalizar endereço      v ]
Endereço e instruções          [ Bairro 5, casa azul junto… ]

[ Marcar no mapa ]     Destino: centro da Matola (aproximado)

          ┌──────────────────────────────────┐
          │                                  │
          │                ⬇                 │   o pino fica no centro;
          │                                  │   é o mapa que se move
          │  [+] [−]                         │
          │  © OpenStreetMap · OpenFreeMap   │
          └──────────────────────────────────┘
          Aproxime o mapa até ver a sua rua.
          [ Usar este ponto ]   [ Fechar mapa ]
```

Regras:

1. **O mapa só carrega depois do clique em «Marcar no mapa»**, tal como os vídeos dos produtos. Antes disso, não há pedidos a terceiros nem peso extra na página.
2. **O pino fica fixo ao centro e o mapa move-se por baixo.** Serve para dedo, rato e teclado (setas, `+` e `−`), sem exigir um arrasto preciso no telemóvel.
3. **«Usar este ponto» só fica activo com o mapa aproximado** (nível 14 ou mais), para ninguém confirmar um ponto com o país inteiro à vista.
4. **O preço só muda ao confirmar o ponto.** Mover o mapa não pede cotações.
5. **O mapa abre dentro do formulário, não noutro diálogo.** O checkout já é um `<dialog>` modal, e um segundo diálogo criado fora dele ficaria inacessível.
6. **Posição inicial:** o ponto já escolhido; senão, a referência provincial do endereço; senão, Moçambique inteiro.

Por modo de endereço:

| Modo | Comportamento |
|---|---|
| Endereço guardado com ponto | Usa o ponto; mostra «Ponto marcado no mapa» e «Ajustar no mapa» |
| Endereço guardado sem ponto | Usa a referência provincial, como hoje, identificada como aproximada, e convida a marcar |
| Localização actual | O GPS continua; depois pode ser corrigido no mapa |
| Endereço personalizado | Passa a poder ter ponto, através do mapa |

Num endereço guardado, o ponto marcado no checkout vale só para essa compra. «Guardar este ponto no endereço» é uma acção separada. O formulário de `/account/addresses` recebe o mesmo mapa.

A lista de referências e os campos de coordenadas continuam disponíveis como alternativa. Se o mapa falhar ou não estiver configurado, a compra segue por aí, com a mensagem «Não foi possível abrir o mapa. Escolha uma referência ou use a sua localização.»

## Validação da distância à estrada

**Regra:** se o destino ficar a mais de **2000 m** da estrada mais próxima conhecida pelo OSRM, não se calcula preço por distância. Aplica-se a qualquer origem do ponto: mapa, GPS, referência ou coordenadas escritas.

O valor vem de medições no OSRM local em 31/12/2026:

| Pontos | Distância à estrada |
|---|---|
| As 11 referências provinciais | 1 a 50 m |
| 11 localidades no continente ou com ponte (Boane, Marracuene, Gurué, Zumbo…) | 6 a 169 m |
| Ilha da Inhaca | 2052 m |
| Reserva do Niassa | 2610 m |
| Baía de Maputo | 10,2 km |
| Parque do Limpopo | 19,2 km |
| Ponto no mar do exemplo | 54,6 km |
| Joanesburgo (fora do mapa) | 387,5 km |

É uma amostra pequena, com um ponto por local. O limite deve ser configurável (`MUVI_ROUTING_MAX_OFFSET_M`, 2000 por omissão) e revisto com casos reais.

O que o comprador recebe:

- **Cotação de um artigo:** a resposta continua a ser 200. O levantamento mantém-se, as entregas não são oferecidas e aparece: «Este ponto fica longe de uma estrada conhecida. Ajuste o pino para a estrada ou entrada mais próxima, ou escolha o levantamento.»
- **Transporte partilhado e pedido de propostas:** são recusados com a mesma mensagem, porque ambos precisam da distância.
- **OSRM indisponível:** mantém a mensagem actual. São situações diferentes, e só uma se resolve mexendo no pino.

O desvio até 2000 m não é somado aos quilómetros cobrados, tal como hoje.

## Alterações na API

### Distância (`delivery`)

- `RoadDistances` passa a ter também uma operação que devolve os quilómetros e o desvio do destino em metros. O OSRM já envia esse desvio em `waypoints[1].distance`, na mesma resposta, sem pedido adicional. A cache guarda os dois valores.
- **O limite é aplicado em `Shipping`, não no adaptador.** O acompanhamento usa `km()` com o GPS do motorista, que pode estar legitimamente fora da estrada, e tem de continuar igual.
- `Shipping` aplica a regra nos três percursos: `quotes`, transporte partilhado e `freightRoute`.
- `ShippingQuotePage` ganha `destinationOffRoad` (booleano). Quando é verdadeiro, `roadDistanceUnavailable` é falso.
- A aproximação em linha recta de `local`/`test` devolve desvio zero, por isso nunca recusa.
- Pedidos e cotações já guardados não são recalculados.

### Endereços (`accounts`)

- `saved_addresses` ganha `latitude` e `longitude`, opcionais. Ambas existem ou nenhuma existe, com limites válidos garantidos por restrição na base. É uma migration nova; a última hoje é a V96.
- Os pontos são arredondados a cinco casas decimais (cerca de 1 m), a mesma precisão enviada ao OSRM.
- Criar com o ponto inclui-o na impressão digital da idempotência. Sem ponto, a impressão fica igual à actual, para os reenvios antigos continuarem válidos.
- Ao editar, segue-se a regra de `geo` nas ofertas: omitir o ponto conserva-o se a província, a cidade e o endereço não mudaram e retira-o se mudaram. `clearPoint: true` remove-o.
- Não se verifica a estrada ao guardar, porque `accounts` não depende de `delivery`. A verificação acontece na cotação.
- Os 53 endereços da base local, e os existentes noutros ambientes, ficam sem ponto e funcionam como hoje.

### Privacidade: corrigir antes de activar o mapa

`GET /api/orders`, `/api/orders/page`, `/api/orders/{id}`, o relatório comercial, o painel, a aceitação de propostas e as rotas de gestão devolvem o pedido guardado com a cotação completa. **O vendedor recebe assim `shipping.latitude` e `shipping.longitude`.** Com referências provinciais o risco era baixo, embora o GPS já envie hoje a posição exacta. Com o pino, passaria a ser a regra.

- Todas as respostas que devolvem o pedido guardado deixam de incluir essas coordenadas, para todos os papéis. Os ecrãs actuais de pedidos não as usam.
- O valor continua guardado no pedido, porque o acompanhamento precisa dele.
- A cotação devolvida ao próprio comprador mantém as coordenadas, usadas para retomar a compra.
- O transportador continua a ver o destino arredondado a duas casas decimais (cerca de 1 km) antes de aceitar. Esta parte já está correcta.
- As coordenadas não entram em registos, avisos, emails, PDFs nem URLs do Muvi.

O OpenFreeMap recebe o endereço IP do comprador e a zona do mapa que este abre. Não recebe conta, morada escrita nem o ponto confirmado. O texto junto ao botão deve dizer que o mapa vem de um serviço externo.

## Alterações no frontend

- Um componente novo de mapa, com `maplibre-gl` (licença BSD-3) importado só após o clique.
- `DeliveryLocation` ganha o tipo `PIN`, e `SAVED` passa a levar coordenadas opcionais.
- Uma única função converte esse valor em ponto e indica a origem (mapa, GPS ou referência). Hoje a conversão está repetida em `TransportPicker`, `SharedTransport` e nos três checkouts. Como consequência, o transporte partilhado passa a funcionar também com endereço personalizado.
- O estilo do mapa vem de uma variável de ambiente. Vazia, esconde o botão.
- Mudar o ponto anula a cotação escolhida e exige nova revisão, como já acontece ao mudar de endereço.
- Textos nos sete idiomas, RTL, temas claro e escuro, foco visível e alvos de 44 px. O estado do mapa é anunciado por texto e a atribuição ao OpenStreetMap fica sempre visível.

## Ordem de entrega

1. **Validação e privacidade.** Desvio à estrada, `destinationOffRoad`, mensagens e remoção das coordenadas nas respostas dos pedidos. Tem valor sem o mapa.
2. **Ponto no endereço guardado.** Migration e contrato, sem mudança visível.
3. **Mapa.** Checkout, carrinho, propostas e página de endereços.

A etapa 3 não deve ser activada sem a 1.

## Verificação

- **Adaptador OSRM:** lê o desvio, guarda-o em cache e mantém o comportamento em `NoRoute`, erro 500 e serviço parado.
- **Cotações:** 1999, 2000 e 2001 m; levantamento disponível com o destino recusado; transporte partilhado e propostas recusados; OSRM parado distinto de ponto longe da estrada.
- **Acompanhamento:** motorista a mais de 2000 m da estrada continua a registar posição.
- **Endereços:** coordenada sozinha recusada, reenvio idêntico, reenvio antigo sem ponto, conservar, retirar e limpar o ponto, conflito de versão e permissões de VIEWER.
- **Privacidade:** vendedor, comprador e gestor não encontram coordenadas em pedidos, relatórios e rotas de gestão; o transportador só vê duas casas decimais.
- **E2E:** os três checkouts com pino, mapa bloqueado pela rede, uso só com teclado, telemóvel e árabe. Os testes simulam o serviço de mapas e não dependem da internet.
- **Manual:** repetir o destino no mar e confirmar a recusa; comparar Boane com pino e com a referência da Matola.

## Documentos a actualizar com o código

`modulo-transportador.md`, `mvp-experiencia.md`, `agents.md` e os READMEs. Aproveitar para corrigir `muvi/AGENTS.md`, `evolucao-comercial.md` e a secção de preço de `modulo-transportador.md`, que ainda dizem que a tarifa usa a linha recta.

## Decisões confirmadas

Confirmadas pelo utilizador em 31/12/2026, com os valores propostos.

1. **Limite de 2000 m.** Com este valor, a Ilha da Inhaca fica só com levantamento. Coerente com transporte por estrada, mas é uma escolha comercial.
2. **Pino fixo ao centro**, em vez de um pino que se arrasta.
3. **OpenFreeMap público** para começar, com o mapa carregado só a pedido.
4. **Coordenadas retiradas das respostas dos pedidos para todos.** O vendedor que faz a própria entrega continua só com a morada escrita, como hoje no ecrã.

## Fontes

- [OpenFreeMap](https://openfreemap.org): sem chave, uso comercial permitido, atribuição obrigatória.
- [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js): licença BSD-3.
- Dados © contribuidores do OpenStreetMap (ODbL).

## Validação (31/12/2026)

- **API.** `./mvnw verify` em H2: 487 testes, sem falhas, 36 omitidos por exigirem PostgreSQL. Em PostgreSQL, numa base nova com a V97: 470 passaram à primeira; 15 falharam por esgotar as ligações da base e passaram ao repetir as três classes em separado; os 2 restantes (`DemoDataTest`, `ShowcaseDataTest`) usam sempre H2 e passaram no `verify`.
- **Frontend.** `pnpm check`, 90 testes unitários e `pnpm build:webpack` sem erros. O MapLibre fica num ficheiro próprio, carregado só ao abrir o mapa.
- **E2E, com o build de produção.** 192 percursos: 181 passaram com quatro em paralelo e mais 7 ao repetir em série. Falharam 3, que falham da mesma forma com o frontend anterior neste ambiente: `offer-conversations` (dois tamanhos) e o percurso principal de `offer-detail`, nas avaliações. Um foi omitido (`account-recovery`).
- **Serviços reais (OSRM e OpenFreeMap).** Destino no mar (`-22, 36`) e Inhaca (`-26.03, 32.93`): só levantamento, com a explicação. Boane com pino (`-26.045, 32.328`): 34 km, contra 15 km pela referência da Matola. Mapa revisto a 1280 e 390 px, nos temas claro e escuro, e em árabe. Antes de abrir o mapa, o navegador não contacta o OpenFreeMap.
- **Não coberto.** Email/SMS reais, MinIO, o servidor de mensagens em tempo real e telemóveis físicos.
