# Sistema de Licitação com IA

Sistema que busca editais de licitação automaticamente no **PNCP** (Portal Nacional de
Contratações Públicas, o portal oficial da Lei 14.133/2021), usa um **agente de IA** para
decidir se a sua empresa pode participar de cada edital e entrega à diretoria um
**pipeline de decisão** com resumos executivos e dashboard.

**O que ele faz**

- Busca diária automática (por padrão às 09h) dos editais publicados no PNCP, com download dos documentos.
- Agente de IA em dois níveis: uma triagem rápida e barata para o volume, e depois uma análise detalhada dos editais que passam.
- Para cada edital: decisão (pode participar, não pode ou inconclusivo), nível de confiança, resumo executivo, pontos de atenção e serviços identificados.
- Base de capacidades da empresa (o que ela faz ou fornece), usada pela IA para decidir.
- Pipeline da diretoria (Pendente, Vamos participar, Não vamos), dashboard com gráficos e filtros por UF, prazo, decisão, situação e busca por texto.
- Usuários com papéis (Administrador, Diretoria, Licitação) e validação da diretoria ("a IA acertou?") com indicador de acerto.

> A IA ajuda a encontrar e triar editais. Ela pode errar: confira sempre o edital antes de participar.

---

## 1. Requisitos

| Item | Mínimo recomendado |
|---|---|
| Servidor | VPS Linux (Ubuntu 22.04/24.04 ou Debian 12), 2 vCPU, 4 GB de RAM, 30 GB de disco |
| Software | Docker 24+ com o plugin Docker Compose (`docker compose version`) |
| IA | Uma chave de API da OpenAI **sua** (https://platform.openai.com/api-keys). O custo de uso é cobrado pela OpenAI direto na sua conta. |
| Acesso | Um domínio/subdomínio (opcional, recomendado) para acessar com HTTPS |

Hospedagem compartilhada (de site/WordPress) **não** serve: é preciso um servidor com Docker.

## 2. Instalação (Docker)

```bash
# 1) Envie o zip para o servidor, descompacte e entre na pasta
unzip Sistema-Licitacao-IA-v1.0.0.zip -d /opt && cd /opt/Sistema-Licitacao-IA

# 2) Crie o arquivo de configuração a partir do exemplo
cp .env.example .env
chmod 600 .env
nano .env
```

No `.env`, preencha **obrigatoriamente**:

| Variável | O que colocar |
|---|---|
| `DJANGO_SECRET_KEY` | Uma chave aleatória longa. Gere com: `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `POSTGRES_PASSWORD` | Uma senha forte para o banco de dados |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | E-mail e senha do primeiro administrador (senha forte, mínimo 8 caracteres) |
| `DJANGO_ALLOWED_HOSTS` | Endereço pelo qual o sistema será acessado, ex.: `licitacao.suaempresa.com.br,localhost` |
| `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` | O endereço completo, ex.: `https://licitacao.suaempresa.com.br` |

Depois suba tudo:

```bash
docker compose up -d --build
docker compose ps                 # todos os serviços devem ficar "running"/"healthy"
docker compose logs -f backend    # acompanhe o primeiro start (migrações e criação do admin)
```

Serviços criados: `db` (Postgres), `redis`, `backend` (API), `worker` (análises em segundo plano),
`beat` (agendamentos) e `frontend` (painel web). Todos reiniciam sozinhos se o servidor reiniciar.

Os dados ficam na pasta `./data` (banco, documentos dos editais e base de conhecimento). **Faça backup dessa pasta.**

### Acessar o painel

Por padrão o painel escuta só no próprio servidor, em `http://127.0.0.1:8080`
(`WEB_BIND` e `WEB_PORT` no `.env`). Você tem duas opções:

- **Recomendado:** colocar um proxy com HTTPS na frente (Nginx, Caddy, Traefik ou o painel da sua VPS)
  apontando o seu domínio para `http://127.0.0.1:8080`.
- **Rede interna/teste:** trocar `WEB_BIND` para o IP do servidor e acessar `http://IP-DO-SERVIDOR:8080`.
  Não exponha o sistema na internet sem HTTPS.

Teste rápido: `curl http://127.0.0.1:8080/api/health/` deve responder `{"status": "ok", ...}`.

## 3. Primeiro acesso e usuários

1. Entre com o `ADMIN_EMAIL` e o `ADMIN_PASSWORD` definidos no `.env`.
   Se deixou a senha em branco, o sistema gerou uma e mostrou no log: `docker compose logs backend | grep -i senha`.
2. Em **Usuários**, cadastre as pessoas da equipe:
   - **Administrador**: configura o agente, as capacidades e os usuários.
   - **Diretoria**: decide no pipeline (Vamos / Não vamos) e valida se a IA acertou.
   - **Licitação**: consulta editais e análises.
3. Recomendado: troque a senha do administrador em **Usuários** depois do primeiro acesso.

Também é possível criar um administrador pela linha de comando:

```bash
docker compose exec backend python manage.py createsuperuser
```

## 4. Configurar a chave da OpenAI

Em **Configuração do Agente > Integração OpenAI**:

1. Cole a sua chave da OpenAI (`sk-...`) e salve. Ela fica guardada no sistema e nunca é exibida de volta.
2. Modelos: por padrão `gpt-5-nano` para a triagem e `gpt-5` para a decisão. Você pode trocar por outros modelos da sua conta.
3. O status muda para **"Chave configurada — IA real ativa"**.

Sem chave, o sistema funciona em **modo heurístico** (por palavras-chave), útil só para testar.

Dica de custo: na OpenAI, defina um limite mensal de gastos (Billing > Limits).

## 5. Cadastrar a base de capacidades da empresa

É isso que "ensina" a IA sobre o que a sua empresa faz. Em **Configuração do Agente**:

1. **Nome da empresa**: o nome que a IA vai considerar na análise.
2. **Instruções** e **Critérios de decisão**: descreva quando a empresa PODE e quando NÃO PODE participar
   (ex.: região de atuação, porte de contrato, atestados que possui, o que não fornece).
3. **Palavras-chave da área** e **fora da área** (uma por linha): ajudam a triagem.
   Em branco, o sistema usa os títulos das capacidades.
4. **Capacidades da empresa**: cadastre cada serviço ou produto com título e uma descrição detalhada
   (quanto mais específico, melhor a decisão). Desative ou apague as capacidades de **exemplo**
   que vêm na instalação (empresa fictícia de serviços gerais).

Para apagar todas as capacidades de exemplo de uma vez:

```bash
docker compose exec backend python manage.py seed_capacidades --limpar
```

Toda alteração nas capacidades reindexa a base de conhecimento automaticamente.

## 6. Buscar editais no PNCP

**Automático:** todo dia às 09h o sistema busca os editais publicados no dia, e a fila de análise
roda continuamente (5 editais por minuto por padrão: `ANALISE_BATCH` e `ANALISE_INTERVALO_SEG` no `.env`).

**Sob demanda** (por exemplo, para carregar os últimos dias logo após instalar):

```bash
# Busca um período (datas no formato AAAA-MM-DD). --modalidades é opcional.
docker compose exec backend python manage.py ingerir_editais --inicio 2026-11-03 --fim 2026-11-07 --modalidades 6,4

# Analisa agora os editais pendentes (ex.: até 50)
docker compose exec backend python manage.py shell -c "from apps.agente.tasks import analisar_pendentes; analisar_pendentes(50)"
```

Modalidades do PNCP (variável `PNCP_MODALIDADES`): 4 = Concorrência eletrônica, 5 = Concorrência presencial,
6 = Pregão eletrônico, 7 = Pregão presencial, 8 = Dispensa, 9 = Inexigibilidade.

Dica: comece com um período curto (1 a 3 dias) para conferir o resultado e o custo da IA.

## 7. Usar no dia a dia

- **Dashboard**: indicadores, decisão da IA, editais por UF, fila de análise e acerto da IA.
- **Editais**: lista com filtros (UF, prazo, decisão, situação, busca por texto); abra um edital para ver a análise completa, os documentos e reanalisar.
- **Pipeline da Diretoria**: mova cada edital entre Pendente, Vamos participar e Não vamos.
- **"A IA acertou?"**: a diretoria marca acerto/erro em cada análise; isso alimenta o indicador de acerto.

## 8. Manutenção

```bash
docker compose logs -f backend worker beat     # logs
docker compose restart                         # reiniciar
docker compose up -d --build                   # aplicar uma atualização do código
docker compose exec db pg_dump -U licitacao licitacao > backup-$(date +%F).sql   # backup do banco
```

Faça backup também da pasta `./data` e guarde o `.env` em local seguro.

### Personalizar o nome no painel

O nome exibido no login e no menu é "Licitação IA". Para usar o nome da sua empresa, edite
`frontend/src/lib/brand.ts` e rode `docker compose up -d --build frontend`.

## 9. Problemas comuns

| Sintoma | Solução |
|---|---|
| Backend não sobe e o log fala em `DJANGO_SECRET_KEY` | Preencha uma chave aleatória longa no `.env` (passo 2). |
| `POSTGRES_PASSWORD` obrigatório | Preencha a senha do banco no `.env`. |
| Erro 400 "Bad Request" ao abrir pelo domínio | Inclua o domínio em `DJANGO_ALLOWED_HOSTS` e rode `docker compose up -d`. |
| Análises marcadas como "heurístico" | A chave da OpenAI não foi configurada ou está inválida/sem crédito. Veja `docker compose logs worker`. |
| Nenhum edital aparece | Rode a busca sob demanda (passo 6) e confira `docker compose logs backend`. O PNCP às vezes fica instável: tente de novo mais tarde. |
| Login bloqueado após várias tentativas | Proteção contra força bruta (10 por minuto por padrão, ajustável em `LOGIN_RATE_LIMIT`): aguarde 1 minuto. |

---

## Para desenvolvedores

**Stack:** Django 5 + Django REST Framework (JWT) · React 19 + Vite + Tailwind · Celery + Redis ·
PostgreSQL · ChromaDB (base de conhecimento com embeddings locais) · Agno + OpenAI (agente de IA).

Rodar sem Docker:

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # sem POSTGRES_DB usa SQLite
python manage.py migrate
ADMIN_EMAIL=admin@local.dev ADMIN_PASSWORD='SenhaForte123!' python manage.py seed_users
python manage.py seed_capacidades
python manage.py runserver 127.0.0.1:8001

# Frontend (outro terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173 (proxy /api -> :8001)
```

Para rodar as tarefas sem Redis em desenvolvimento: `CELERY_TASK_ALWAYS_EAGER=True` no `backend/.env`.

Testes: `cd backend && python manage.py test`.

Estrutura:

```
backend/   API Django (apps: accounts, editais, agente) + Celery
frontend/  Painel React (servido por Nginx no Docker, com proxy de /api para o backend)
docker-compose.yml  Postgres, Redis, backend, worker, beat, frontend
.env.example        Modelo de configuração (copie para .env)
```

## Licença de uso

Licença de uso para a empresa compradora: pode instalar e usar para a própria empresa ou para
atender clientes como serviço. Não é permitido revender ou redistribuir o código-fonte.
