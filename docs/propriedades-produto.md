# Características dos produtos

Decisão confirmada pelo utilizador em 28/11/2026.

- A plataforma define, por categoria, a lista de características disponíveis (`AttributeSchemas`). O vendedor escolhe quais preencher e a ordem; não inventa nomes.
- Características com um conjunto natural de valores (material, cor, classe, estado, garantia…) têm opções; o vendedor escolhe uma e a API guarda a grafia canónica. Marca, modelo, medidas e semelhantes continuam a ser escritos.
- A ordem do vendedor fica em `products.attribute_order` (V95), porque o `jsonb` não a preserva. Produtos antigos mostram primeiro os campos da categoria e depois os restantes por nome.
- Valores guardados antes do catálogo continuam aceites enquanto não mudam, para os produtos antigos poderem ser editados.
- A página do produto mostra a tabela «Características principais» pela ordem do vendedor; as opções são traduzidas na apresentação, o valor guardado não.
- Os filtros do mercado continuam limitados aos campos da categoria.
