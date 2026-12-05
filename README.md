# XUI Gestor — versão inicial 0.1

Código-fonte de um SaaS de importação M3U e cobrança pelo uso do próprio sistema.
O cliente conecta seu XUI; a assinatura do SaaS não bloqueia linhas de assinantes IPTV.

## Estado da entrega

Esta é uma implementação inicial executável, não uma integração 100% homologada com XUI.
O painel publicado é privado e não inclui a API Python nem acesso ao servidor do cliente.
O código não contém seu backup, contas, chaves TMDB ou credenciais reais.

Implementado:
- Painel React: visão geral, importação, fontes/AutoSync, filtros por tipo de conteúdo,
  servidores, histórico, assinatura, indicações, clientes, criação/edição de planos.
- API Python/FastAPI: cadastro, login, sessões com expiração, autorização por cliente,
  limite de servidores, faturas recorrentes internas, suspensão por vencimento,
  reativação por evento de pagamento validado e bônus de indicação em dias.
- Agente Python local: leitura do inventário XUI, chave TMDB local, parser M3U,
  classificação conservadora, categorias, bouquets, séries/episódios, modos direto
  e on-demand, atualização idempotente de itens da mesma fonte, fila com lease,
  histórico e atualização periódica.
- Avisos por SMTP, após a cobrança possuir link de pagamento.

Ainda depende de integração/validação:
- Escolha do gateway (Asaas, Mercado Pago, outro), adaptador para criar cobranças,
  verificar os webhooks específicos e conciliar estornos/chargebacks. O contrato
  interno assinado existe, mas NÃO é uma integração pronta com qualquer gateway.
- Instalação da API em VPS com HTTPS, agente no XUI e configuração do SMTP.
- Homologação da gravação em uma cópia do XUI e do comando local de atualização
  de cache/início dos streams. Sem esse comando o status é pending_activation.
- O modo de simulação valida leitura/classificação/TMDB, mas não testa escrita SQL.
- Os menus adicionais das referências (EPG, jogos do dia, coletâneas, ranking de
  mais assistidos, categorizador amplo, contas vinculadas, comissões em dinheiro,
  FAQ/termos e sincronização isolada de TMDB) NÃO foram implementados nesta versão.
- "Filmes", "Séries" e "Canais ao vivo" abrem a importação filtrada; não são ainda
  navegadores de todo o catálogo do XUI.
- Não há upload remoto de arquivo M3U: a inspeção do arquivo é local; AutoSync usa URL.
- Não há recuperação de senha por e-mail nem autenticação multifator nesta versão.

## Arquitetura

1. Painel em `app/`: conecta à API por HTTPS. Token de sessão em memória, sem salvar senha.
2. API em `service/`: banco próprio SQLite, separado do XUI; manter um único nó nesta fase.
3. Agendador `service/worker.py`: enfileira fontes e gera faturas de renovação a cada minuto.
4. Agente em `agent/`: faz chamadas HTTPS de saída; MySQL não precisa ficar exposto.

Cada fonte fica vinculada ao usuário e ao agente. O agente consulta somente tarefas
atribuídas a ele. Usuários vencidos podem entrar e consultar/pagar cobranças, mas não
podem criar servidores, importar ou sincronizar. O XUI e conteúdos já importados não
são apagados nem bloqueados. Um bloqueio administrativo permanece mesmo após pagamento.

## Instalar o serviço central (VPS Linux, Python 3.11+)

Use uma VPS de gerenciamento. Não execute o backup SQL no servidor de produção.
Copie o projeto para `/opt/xui-gestor`, instale Python/venv e execute:

```bash
sudo useradd --system --home /opt/xui-gestor --shell /usr/sbin/nologin xuigestor
sudo install -d -m 700 -o xuigestor -g xuigestor /var/lib/xui-gestor
sudo install -d -m 750 -o root -g xuigestor /etc/xui-gestor
cd /opt/xui-gestor
python3 -m venv .venv
.venv/bin/pip install -r service/requirements.lock.txt
.venv/bin/python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Copie `service/env.example` para `/etc/xui-gestor/api.env`. Preencha a chave gerada,
`GESTOR_ORIGINS` com a origem exata do painel (sem barra final) e configure os serviços.
Guarde cópia segura da chave: as fontes criptografadas dependem dela para recuperação.
Não envie as chaves pelo chat. Use permissões root:xuigestor 640 no arquivo.

Crie o administrador com o ambiente carregado localmente:

```bash
cd /opt/xui-gestor/service
sudo bash -c 'set -a; . /etc/xui-gestor/api.env; set +a; exec /opt/xui-gestor/.venv/bin/python app.py admin'
sudo chown -R xuigestor:xuigestor /var/lib/xui-gestor
sudo cp xui-gestor-api.service xui-gestor-worker.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now xui-gestor-api xui-gestor-worker
```

Publique `127.0.0.1:8097` por proxy reverso HTTPS com seu domínio. Exemplo Caddy:

```text
api.seudominio.com {
    reverse_proxy 127.0.0.1:8097
}
```

No painel, use **Conectar conta** com a URL da API e o administrador criado.
Crie planos/preços e a regra de indicação. Cadastre cada cliente pela tela de cadastro.
Até configurar o gateway, o ADM pode ajustar vigência/plano para testes pela tela Clientes.

## Instalar o agente no XUI

No servidor do cliente, copie `agent/` e `service/requirements.lock.txt`. Crie o mesmo
usuário de serviço e ambiente virtual. Cadastre um servidor no painel e copie o token
exibido uma única vez. Preencha `agent/config.example.json`, salvando como
`/etc/xui-gestor/agent.json` com dono xuigestor e permissão 600.

O usuário MySQL é configurado localmente. O agente precisa SELECT em settings,
servers, streams_types; SELECT/INSERT/UPDATE nas tabelas de catálogo e bouquets.
Não precisa credenciais de clientes finais, acesso à tabela lines, DROP, DELETE ou
permissão remota irrestrita. GET_LOCK deve estar disponível.

```bash
sudo chown xuigestor:xuigestor /etc/xui-gestor/agent.json
sudo chmod 600 /etc/xui-gestor/agent.json
sudo cp /opt/xui-gestor/agent/xui-gestor-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now xui-gestor-agent
```

1. Mantenha `apply_imports: false` inicialmente.
2. No painel, escolha o servidor cadastrado e o destino real dentro do XUI.
3. Adicione uma URL M3U pequena com conteúdo de teste; escolha tipo, categoria e bouquets.
4. Confira simulação, correspondências TMDB e itens que exigem revisão.
5. Teste `apply_imports: true` SOMENTE em cópia isolada do XUI e valide os registros.
6. Configure `post_import_command` como lista de argumentos de um comando LOCAL
   validado para sua versão. Não há comando universal presumido nesta entrega.
   O processo executa como xuigestor; configure apenas permissões necessárias ao hook.
7. Valide exibição, atualização do cache e reprodução no painel/aplicativo antes de
   habilitar o agente no XUI de produção.
8. Configure o intervalo de AutoSync. O agendador central e agente precisam ficar ativos.

Fonte M3U: aceita HTTP/HTTPS públicos, até 100 MB e 100 mil entradas. Endereços privados
são bloqueados e redirects revalidados. Não reproduz nem baixa os vídeos.
Tipos não identificados exigem escolha explícita. Episódios devem ter S01E01 ou 1x01.
Não remove conteúdos ausentes na lista. Identidade usa fonte + tipo + grupo + nome;
renomeações são tratadas como novos itens e precisam de revisão de duplicatas.
Credenciais podem existir nas URLs de origem gravadas no próprio XUI, como em importações
normais do painel; limite acesso ao MySQL e aos backups.

## Mapeamento conferido no backup fornecido

| Informação | Tabela/campo |
|---|---|
| Tipo canal/filme/episódio | streams.type, resolvido por streams_types.type_key |
| Link(s) | streams.stream_source (array JSON) |
| Modo direto | streams.direct_source |
| On-demand | streams_servers.on_demand |
| Servidor do conteúdo | streams_servers.server_id |
| Categorias | streams_categories e streams.category_id (array JSON) |
| Bouquets | bouquets.bouquet_channels / bouquet_movies / bouquet_series |
| Dados de filme | streams.movie_properties, tmdb_id, stream_icon |
| Série | streams_series |
| Temporada/episódio | streams_episodes |
| Chave e idioma TMDB | settings.tmdb_api_key / tmdb_language |

Tipo do conteúdo e modo de reprodução são escolhas distintas. Nesta versão modo direto
exclui on-demand. On-demand aplica-se apenas a canais, não a filmes/séries.
Categoria fixa deve corresponder ao tipo; listas mistas devem usar grupos automáticos.
A escrita é transacional por item. Um problema posterior não desfaz itens já confirmados;
reexecutar a mesma fonte atualiza os registros marcados pelo importador.

## Integração de pagamentos (contrato interno)

O adaptador do gateway deve criar uma cobrança com referência à fatura local, salvar
`provider_id` e `payment_url`, validar a autenticidade do webhook do gateway e consultar
seu status/valor na API oficial. Somente então emitir `POST /payments/confirmed`.
Nunca exponha `PAYMENT_WEBHOOK_SECRET` ao navegador ou cliente.

Payload:
```json
{"event_id":"id-unico-do-evento","payment_id":"id-do-pagamento","invoice_id":"id-local","amount_cents":4900,"currency":"BRL","status":"paid"}
```
Headers: `x-timestamp` (segundos Unix), `x-signature` (HMAC-SHA256 hexadecimal de
`timestamp + '.' + corpo JSON exato`, usando PAYMENT_WEBHOOK_SECRET). Janela de 5 minutos.
Cada evento e pagamento é único. O valor deve corresponder à fatura. A vigência é
prorrogada uma única vez; a recompensa por indicação é aplicada uma vez por indicado.
A API não considera a simples abertura do link de pagamento uma confirmação.

Faturas são geradas três dias antes de expirar e não se repetem enquanto houver uma
pendente. O preço/duração da fatura é um snapshot; editar planos não altera cobranças
emitidas. SMTP envia o aviso após haver link. Configure `SMTP_*` no ambiente do serviço.
WhatsApp, estornos, conciliação de gateway e comissões em dinheiro não estão integrados.

## Verificação

```bash
.venv/bin/python -m unittest discover -s tests -v
node node_modules/typescript/bin/tsc --noEmit
```

Testes cobrem parser, isolamento de cliente, posse da tarefa, suspensão por vencimento,
pagamento idempotente, rejeição de webhook inválido, valor divergente, bloqueio manual,
indicação única e renovação sem duplicar fatura. Não substituem teste com MySQL/XUI real.

## Dependências e frontend

`pnpm-lock.yaml` fixa as dependências do frontend; `service/requirements.lock.txt` registra
as dependências Python testadas. O frontend usa React/Vinext no ambiente Sites.
Os serviços Python são independentes e devem rodar na VPS. Não existem credenciais
padrão de administrador nem cobranças reais geradas durante a criação deste projeto.

## Referências de API

- https://developer.themoviedb.org/reference/search-movie
- https://developer.themoviedb.org/docs/authentication-application
- https://developer.themoviedb.org/docs/search-and-query-for-details
