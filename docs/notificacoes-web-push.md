# Notificações do Muvi no dispositivo

Em **Notificações → Preferências → Notificações neste dispositivo**, escolha **Activar neste dispositivo** e autorize o navegador. A escolha aplica-se ao perfil do navegador em que foi feita. No iPhone ou iPad, adicione o Muvi ao ecrã principal e abra-o daí. Em desenvolvimento com `next dev`, o service worker fica desactivado. Use um build de produção em HTTPS ou localhost para experimentar.

O aviso do sistema usa a língua escolhida na activação, contém uma mensagem genérica e abre a caixa de notificações da aplicação. Conteúdo comercial e dados da conta ficam na caixa privada. Desactivar revoga a subscrição no servidor e fecha os avisos apresentados neste navegador. Terminar sessão tenta revogar o dispositivo na API e retirar a subscrição no navegador. As restantes subscrições da conta continuam a funcionar.

## Configuração da API

O canal fica desligado por omissão. Gere um par VAPID P‑256 uma vez por ambiente e guarde-o na configuração privada da API. Este exemplo usa o Node.js do projecto e cria um ficheiro local com permissões restritas.

```sh
umask 077
node --input-type=module > .env.push <<'JS'
import { generateKeyPairSync } from "node:crypto";
const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "prime256v1" });
const { x, y } = publicKey.export({ format: "jwk" });
const point = Buffer.concat([Buffer.of(4), Buffer.from(x, "base64url"), Buffer.from(y, "base64url")]);
console.log("MUVI_PUSH_PUBLIC_KEY=" + point.toString("base64url"));
console.log("MUVI_PUSH_PRIVATE_KEY=" + privateKey.export({ format: "jwk" }).d);
JS
```

Adicione os valores ao ficheiro de ambiente já usado pelo serviço da API, com `MUVI_PUSH_SUBJECT` definido para um contacto real no formato `mailto:` ou um URL HTTPS e `MUVI_PUSH_ENABLED=true`. A API usa a chave Base64 de 32 bytes de `MUVI_NOTIFICATION_SECRET_KEY` para cifrar a subscrição na base de dados. Preserve as chaves em backups privados. A rotação VAPID exige nova activação nos dispositivos existentes.

O frontend usa o BFF existente. A rota privada `/api/notifications/push` recebe a subscrição após consentimento. A chave pública é disponibilizada por essa rota. A chave privada VAPID e a chave de cifragem ficam na API. Na Vercel, a mesma origem HTTPS que serve o frontend tem de servir `/sw.js`.

## Entrega

A criação de cada aviso interno agenda uma tarefa durável por dispositivo activo. A entrega revalida o dispositivo, a associação à conta, o acesso ao aviso e a leitura, com uma janela máxima de 24 horas. As tentativas usam o mesmo identificador para agrupar o mesmo aviso no fornecedor de push e no sistema. Respostas HTTP 404 e 410 removem a subscrição expirada. O trabalho usa a outbox com uma fila de processamento própria, sem efectuar pedidos ao fornecedor de push dentro da transacção de negócio.
