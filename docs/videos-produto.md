# Vídeos de produto

## Decisão

Os vídeos dos produtos são **links** para vídeos públicos já alojados no YouTube, Facebook, Instagram ou TikTok. A Muvi não recebe ficheiros de vídeo: poupa armazenamento e transcodificação, e cada vídeo é servido pela CDN da própria plataforma. O vídeo pertence ao produto, como as fotografias, por isso aparece em todas as ofertas e variantes do produto. Editar os vídeos não altera preços, stock, snapshots dos pedidos nem a pesquisa.

## Plataformas e formas aceites

| Plataforma | Links aceites | URL canónico guardado | Leitor (iframe) |
| --- | --- | --- | --- |
| YouTube | `youtube.com/watch?v=`, `/shorts/`, `/embed/`, `/live/`, `youtu.be/`, `youtube-nocookie.com/embed/` | `https://www.youtube.com/watch?v={id}` ou `/shorts/{id}` | `https://www.youtube-nocookie.com/embed/{id}` |
| TikTok | `tiktok.com/@conta/video/{id}` | `https://www.tiktok.com/@conta/video/{id}` | `https://www.tiktok.com/player/v1/{id}` |
| Instagram | `/p/`, `/reel/`, `/reels/`, `/tv/{código}`, com ou sem a conta antes | `https://www.instagram.com/{p\|reel\|tv}/{código}/` | `https://www.instagram.com/{p\|reel}/{código}/embed/` |
| Facebook | `/{página}/videos/[título/]{id}`, `/watch?v={id}`, `/video.php?v={id}`, `/reel/{id}` | `https://www.facebook.com/watch/?v={id}` ou `/reel/{id}` | `https://www.facebook.com/plugins/video.php?href=…` |

Os hosts aceites são uma lista fechada (domínio principal e `www.`, `m.` e, no Facebook, `web.`). Shorts, Reels e TikTok ficam marcados como verticais (9:16) e os restantes usam 16:9.

Os links curtos que só se resolvem com um pedido à rede (`vm.tiktok.com`, `fb.watch`, `facebook.com/share/…`) são recusados, com uma mensagem a pedir o link completo. Canais, perfis, listas de reprodução e fotografias também são recusados.

## Validação e normalização

`ProductVideo` (domínio do `catalog`) valida cada link sem contactar a rede, o que evita SSRF e dependências externas na API:

- texto obrigatório, até 500 caracteres; sem esquema assume `https://`, e qualquer outro esquema (`http:`, `javascript:`, `ftp:`…) é recusado;
- sem credenciais nem porta, com o host na lista fechada e sem distinção de maiúsculas;
- identificador extraído por padrão estrito: 11 caracteres no YouTube, 10 a 25 dígitos no TikTok, 5 a 25 dígitos no Facebook e 5 a 40 caracteres `[A-Za-z0-9_-]` no Instagram;
- guarda-se apenas o URL canónico reconstruído, sem parâmetros de rastreio (`si`, `igsh`, `mibextid`, `t`…). Voltar a validar o URL canónico devolve o mesmo vídeo.

O produto aceita até **30 vídeos**, pela ordem escolhida pelo vendedor, e recusa o mesmo vídeo repetido (mesma plataforma e identificador, qualquer que seja a forma do link). O pedido era "tantos quantos o dono decidir". O tecto técnico protege a página e a resposta contra abuso e pode ser revisto sem migration (`ProductVideo.MAX_PER_PRODUCT` e `maxProductVideos`).

`lib/product-videos.ts` espelha estas regras no navegador para dar resposta imediata, mas a API continua a ser a autoridade. Antes de montar o iframe, o frontend volta a validar o identificador recebido.

## Contrato

- `POST /api/catalog/products` aceita `videoUrls: string[]` opcional. O fingerprint de criação só inclui os vídeos quando existem, por isso os produtos e as chaves de idempotência anteriores mantêm a identidade.
- `PATCH /api/catalog/products/{id}` aceita `videoUrls` com a versão obrigatória. `null` ou o campo omitido mantêm os vídeos actuais, para os clientes antigos continuarem a funcionar; `[]` remove todos. O reenvio idêntico da revisão anterior é idempotente e versões antigas dão conflito. Um link inválido devolve 400 "Vídeo N: …" sem alterar a revisão.
- Leitura: o produto (`/api/catalog/products/{id}`, `/editing`) e as ofertas (`OfferView.videos`) devolvem `{ platform, videoId, url, vertical }`.
- Persistência: a V91 acrescenta `products.video_urls jsonb not null default '[]'` com os URLs canónicos.

## Reprodução, privacidade e CSP

- O detalhe da oferta mostra a secção "Vídeos", com o separador correspondente, só quando há vídeos.
- **Carregamento por clique:** antes de o visitante escolher reproduzir, não se monta nenhum iframe nem se carregam scripts ou miniaturas de terceiros, para que o Google, a Meta ou a TikTok não recebam o IP do visitante. Um texto curto avisa que a plataforma pode recolher dados durante a reprodução.
- O iframe tem `sandbox` (scripts, mesma origem, apresentação e popups), `referrerpolicy="strict-origin-when-cross-origin"` e `loading="lazy"`. O YouTube usa o domínio `youtube-nocookie.com` e não se usam os scripts `embed.js` do Instagram nem do TikTok.
- Cada vídeo tem sempre a ligação "Abrir no {plataforma}" (`noopener noreferrer nofollow`), útil quando o autor não permite incorporação ou o vídeo deixou de ser público.
- `next.config.ts` envia em todas as páginas `Content-Security-Policy: frame-src https://www.youtube-nocookie.com https://www.facebook.com https://www.instagram.com https://www.tiktok.com`, gerado a partir de `videoFrameOrigins`. Esta política não restringe scripts nem outros recursos, porque ainda não existe CSP geral nas páginas.
- Os textos estão nos sete idiomas, com o botão de reprodução espelhado em RTL. Os links do vendedor não são traduzidos.

## Interface

- Os formulários de publicação (`PublishOffer`) e de edição (`ProductEditor`) partilham o `ProductVideosInput`: colar o link, "Adicionar vídeo" ou Enter, validação imediata, lista ordenada com a plataforma, "Mover vídeo N para cima" e "Remover vídeo N".
- Na publicação, os links entram no rascunho local (`videoUrls`) e mudar os vídeos reinicia a chave de criação do produto.

## Limitações conhecidas

- A plataforma não verifica se o vídeo existe, é público ou permite incorporação; a ligação de saída cobre esses casos. Um vídeo pode mudar ou ser removido na plataforma de origem depois de publicado, e a denúncia de oferta continua disponível.
- O SEO ainda não publica `VideoObject`, porque exigiria miniatura e data de publicação obtidas a terceiros.
