# Pesquisa multilíngue e tolerante a erros

Decisão de 13/11/2026. A pesquisa de ofertas e procuras encontra anúncios escritos em português quando o termo vem noutra língua da interface ou tem um erro de digitação simples.

| Pesquisa | Encontra | Mecanismo |
|---|---|---|
| `arroz com feijao` | Arroz com feijão | FTS `muvi_portuguese` com `unaccent` |
| `arrroz`, `vsao` | arroz, vaso | trigramas + edições limitadas (≥ 4 letras) |
| `rice`, `riz`, `米`, `चावल` | arroz | glossário curado |
| `rce` | arroz | glossário com erro (rce → rice) |
| `vso` | vasos | vocabulário público: falta uma letra nas quatro primeiras |

## Regras

- **Glossário curado** (`search_concepts`, `search_aliases`, migração V72):
  - Liga cada conceito ao termo canónico português, aos sinónimos e às formas em en/fr/zh/ar/hi/tr.
  - É dado versionado: novos termos entram por migração revista, nunca por utilizadores.
  - Expande uma palavra da pesquisa para todos os termos do conceito. Não traduz anúncios nem altera o conteúdo escrito pelos vendedores.
  - Evite termos ambíguos com palavras portuguesas (por exemplo `pot`, `pen`, `pasta`). Evite também termos latinos com menos de três letras.
- **Erros no glossário:** uma palavra desconhecida pode corresponder a um termo do glossário com a mesma primeira letra:
  - três letras: falta uma letra nas quatro primeiras do termo;
  - quatro ou cinco letras: uma edição;
  - seis ou mais letras: duas edições (uma troca de letras adjacentes conta como uma).
- **Termos de três letras** (só PostgreSQL):
  - Só são aproximados quando a palavra não existe no vocabulário público nem no glossário. Por isso `sal` não encontra `saul`.
  - Os candidatos vêm de `search_vocabulary` (V73), as palavras distintas das projecções públicas.
  - A tabela só recebe inserções; palavras antigas apenas geram candidatos que o FTS rejeita.
  - Palavras com uma ou duas letras continuam exactas.
- **Relevância e filtros:**
  - Ordem: texto exacto, depois palavra exacta (1.0), glossário exacto (0.9), aproximação, glossário com erro (0.45) e, por fim, termo curto (0.4).
  - Todas as palavras úteis continuam obrigatórias, e cada uma pode ser satisfeita por qualquer destes mecanismos.
  - Os filtros continuam a ser aplicados antes de contar e paginar, e o limite de 200 caracteres mantém-se.
- **Pesquisas guardadas e procuras** usam o mesmo plano (`FullTextQuery`), por isso os avisos consideram os sinónimos sem mudar a identidade das subscrições.
- **Palavras de outra língua:** uma palavra que é termo exacto do glossário noutra língua (`rice`, `riz`) não passa pela aproximação portuguesa. Sem isto, `rice` reduz-se ao radical `ric` e encontra `recém`.
- **Aviso no mercado:**
  - `GET /api/offers` devolve `interpretedQuery` quando alguma palavra foi alargada para outra forma, com a pesquisa reescrita, por exemplo `rce` → `arroz`.
  - O mercado mostra "Inclui resultados para «…»." nos sete idiomas.
  - Não há aviso quando só mudam acentos ou maiúsculas (`feijao` → `feijão`).
- **H2** aplica apenas o glossário exacto, como alternativa portátil.
