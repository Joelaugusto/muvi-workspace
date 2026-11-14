# Muvi — Arquitectura proposta

Para o Muvi, a proposta é começar com um **monólito modular em Java + Spring Boot + PostgreSQL**, com módulos bem separados e processamento assíncrono para integrações.

Isso permite desenvolver e operar o MVP com poucos componentes, mantendo uma estrutura que pode crescer. A parte que merece maior rigor desde o início é a consistência entre **pedido, stock, pagamento, entrega, disputa e transferência ao vendedor**.

A proposta assume que o dinheiro é libertado depois da confirmação de recepção **do produto**.

## 1. Estrutura geral

```mermaid
flowchart TD
    U["Compradores, vendedores e operadores"] --> W["Aplicação web — Next.js"]
    W --> T["Traefik — HTTPS"]
    T --> A["API Muvi — Spring Boot"]
    W --> K["Keycloak — autenticação"]
    A --> K

    subgraph Backend["Monólito modular"]
        A --> C["Catálogo, ofertas e procura"]
        A --> O["Pedidos, stock e entregas"]
        A --> P["Pagamentos e disputas"]
        C --> D[("PostgreSQL")]
        O --> D
        P --> D
        J["Worker — tarefas persistentes"] --> D
    end

    J --> F["Parceiro de pagamentos"]
    F -->|"Confirmações"| A
    J --> N["Email e SMS"]
    A --> S["Armazenamento de imagens e documentos"]
```

A API e o worker podem começar **dentro da mesma aplicação**. Posteriormente, o worker pode executar num processo separado, usando o mesmo código.

## 2. Módulos do negócio

Cada módulo deve possuir as suas regras, tabelas e interfaces de acesso.

| Módulo | Responsabilidade |
|---|---|
| `accounts` | Perfis, empresas, membros e permissões |
| `catalog` | Produtos, categorias, atributos, imagens e unidades |
| `offers` | Anúncios, preços, quantidades mínimas e condições de venda |
| `inventory` | Disponibilidade, lotes e reservas de stock |
| `demand` | Necessidades dos compradores, propostas e negociação |
| `orders` | Pedidos, itens, condições acordadas e cancelamentos |
| `payments` | Cobranças, registo financeiro, comissões, reembolsos e transferências |
| `delivery` | Recolha, entrega e comprovativos |
| `disputes` | Reclamações, evidências e resolução |
| `reputation` | Avaliações associadas a operações reais |
| `notifications` | Avisos aos participantes |
| `marketplace` | Página pública dos vendedores e painel comercial composto |

Contratos recorrentes, contratação de armazenamento, optimização de rotas e financiamento entram posteriormente.

**Módulos não significam aplicações separadas:** inicialmente, tudo isso é entregue num único backend.

O teste de arquitectura verifica as fronteiras entre pacotes e rejeita ciclos entre módulos. Os testes de integração estão agrupados por funcionalidade.

## 3. Organização interna do código

Organizaria primeiro por domínio e, dentro de cada módulo, por responsabilidade:

| Área | Exemplo no módulo `orders` |
|---|---|
| `api` | Controllers, pedidos HTTP e respostas |
| `application` | Criar pedido, cancelar pedido, confirmar recepção |
| `domain` | Pedido, regras e transições de estado |
| `infrastructure` | Persistência e adaptadores técnicos |

Outro módulo chama uma interface como `ReserveStock` ou `RequestPayment`. Não altera directamente os repositórios e entidades internos de `inventory` ou `payments`.

Dentro do monólito, essas chamadas são **chamadas Java**, sem HTTP entre módulos.

Adoptaria DDD e arquitectura hexagonal sobretudo onde existem regras complexas. Cadastros simples podem ter uma implementação mais directa.

## 4. Modelo preparado para várias categorias

O centro do Muvi deve ser o **participante comercial**, que pode ser pessoa ou organização. O mesmo participante pode comprar, vender e prestar serviços.

Também separaria estes conceitos:

| Conceito | Exemplo |
|---|---|
| Produto | Vaso de cerâmica de 30 cm |
| Oferta | Fornecedor vende por 250 MT, mínimo de 10 unidades |
| Stock ou lote | 500 unidades disponíveis em Matola |
| Procura | Hotel precisa de 100 unidades até determinada data |
| Pedido | Compra de 100 unidades com preço e entrega acordados |

Os campos comuns ficam em colunas relacionais. Atributos específicos — material do vaso, raça do animal ou variedade da planta — podem ficar em **JSONB, validados conforme a categoria**.

Preço, moeda, stock e estados financeiros permanecem estruturados. Cada item do pedido guarda uma cópia das condições acordadas, para que alterações futuras no anúncio não alterem compras existentes.

Para o MVP, adoptaria **um vendedor por pedido**. Uma compra com vários vendedores pode evoluir para um conjunto de pedidos independentes, cada um com entrega e liquidação próprias.

## 5. Pagamentos: o núcleo mais sensível

A experiência comercial pode continuar a ser “o cliente paga ao Muvi”. Tecnicamente, desenharia a integração para que **a custódia e movimentação efectiva dos fundos sejam suportadas por um parceiro habilitado**, com condições de retenção e liquidação confirmadas para Moçambique.

O Muvi regista e coordena o fluxo; uma linha na base de dados marcada como “retido” não garante, por si só, que o dinheiro está protegido.

O fluxo proposto seria:

1. Criar o pedido e reservar stock por um prazo definido.
2. Iniciar a cobrança através do parceiro.
3. Confirmar o pagamento por comunicação autenticada do parceiro.
4. Autorizar a preparação e entrega.
5. Registar a confirmação de recepção.
6. Verificar se existe disputa ou outro bloqueio.
7. Solicitar a transferência ao vendedor.
8. Confirmar o resultado e reconciliar os movimentos financeiros.

**Pedido, pagamento e entrega devem ter estados separados.** Um produto pode estar entregue enquanto a transferência ao vendedor ainda está em processamento.

Dentro de `payments`, manteria:

- **Registo financeiro de partidas dobradas:** movimentos equilibrados, preservados e corrigidos por lançamentos de reversão.
- **Idempotência:** repetir uma operação não pode gerar uma segunda cobrança ou transferência.
- **Reconciliação:** comparar os registos do Muvi com as operações efectivamente realizadas pelo parceiro.
- **Valores exactos:** `BigDecimal`/`NUMERIC`, sempre acompanhados da moeda.
- **Auditoria:** quem autorizou, quando, porquê e com que referência externa.

Webhooks podem chegar repetidos ou fora de ordem. Por exemplo, a documentação da Stripe descreve essas condições e mecanismos de idempotência; é utilizada aqui como referência técnica, sem assumir que será o parceiro do Muvi. [2][3]

Se uma transferência sofrer timeout, o estado deve ficar **pendente de confirmação**, com consulta ao parceiro antes de qualquer nova tentativa que possa duplicá-la.

A abertura de uma disputa e a autorização de libertação precisam disputar o mesmo controlo transaccional, evitando que ambas sejam aceites simultaneamente. O PostgreSQL oferece bloqueios de linha para coordenar alterações concorrentes. [4]

Também será necessário definir o que acontece quando o comprador não confirma a recepção: prazo, evidências e intervenção do suporte. Essa regra deve existir antes de automatizar a libertação.

## 6. Comunicação e tarefas em segundo plano

Usaria dois mecanismos:

- **Chamadas síncronas** para regras imediatas, como verificar disponibilidade e reservar stock.
- **Eventos persistentes** para notificações, integrações e tarefas que podem continuar depois da resposta HTTP.

Por exemplo, ao confirmar uma recepção, a mesma transacção grava a alteração e uma tarefa durável. O worker processa essa tarefa depois. Assim, uma falha entre gravar a entrega e iniciar o processamento financeiro não perde a operação.

Pode-se implementar isso com uma **outbox transaccional**. O Spring Modulith também dispõe de um registo persistente de publicações de eventos e mecanismos de recuperação. [5]

Na implementação, a configuração da aplicação coordena o worker e os módulos publicam através das portas de `shared/application`. As transacções dos casos de uso são configuradas na composição da aplicação, incluindo quando o worker chama esses casos de uso.

RabbitMQ pode entrar quando houver vários consumidores ou processos independentes. Para o início, PostgreSQL e um worker persistente são suficientes para a proposta.

## 7. Stack e operação

| Componente | Escolha proposta |
|---|---|
| Interface | Next.js + TypeScript, responsiva para telemóvel |
| Backend | Java + Spring Boot + Spring MVC |
| Persistência | Spring Data JPA; SQL específico para consultas necessárias |
| Base de dados | PostgreSQL, com migrations Flyway |
| Autenticação | Keycloak |
| Ficheiros | Armazenamento compatível com S3 |
| Execução | Docker Compose + Traefik |
| CI/CD | GitLab CI |
| Monitorização | Logs estruturados, métricas, alertas e identificação das operações |

O Keycloak gere identidade e autenticação. **As permissões comerciais ficam no Muvi:** pertencer a uma empresa, consultar determinado pedido ou autorizar um reembolso.

Uma base de dados do Muvi pode servir todos os módulos, com propriedade clara das tabelas. Dados comerciais privados precisam de autorização por organização e por transacção; anúncios públicos têm regras diferentes.

Para um piloto, uma VM pode ser suficiente, aceitando que será um ponto único de falha. Backups fora da VM, recuperação testada e alertas sobre pagamentos pendentes são parte da operação inicial.

## 8. Ordem de implementação

O primeiro fluxo completo seria construído nesta sequência:

1. Contas, organizações e permissões.
2. Catálogo, ofertas, pesquisa e stock.
3. Procura, propostas e pedidos.
4. Integração de pagamentos, registo financeiro e reconciliação.
5. Entrega, confirmação, disputas e transferência ao vendedor.
6. Reputação e painel operacional.

A primeira validação deve cobrir uma compra de ponta a ponta, incluindo falhas: pagamento duplicado, stock disputado por dois compradores, timeout na transferência e disputa aberta durante a libertação.

A separação em microsserviços só entraria quando um módulo demonstrasse necessidade concreta de escala, isolamento ou evolução independente. Até lá, **as fronteiras entre módulos e a fiabilidade do fluxo comercial são o investimento arquitectural mais importante para o Muvi**.

## Referências técnicas

1. [Spring Modulith — Fundamentals](https://docs.spring.io/spring-modulith/reference/fundamentals.html)
2. [Stripe — Webhooks](https://docs.stripe.com/webhooks)
3. [Stripe — Idempotent requests](https://docs.stripe.com/api/idempotent_requests)
4. [PostgreSQL — Explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html)
5. [Spring Modulith — Working with application events](https://docs.spring.io/spring-modulith/reference/events.html)
