FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependências de sistema (psycopg binary já traz libpq; build-essential p/ wheels eventuais)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

# Baixa o modelo local de embeddings da base de conhecimento já no build
# (evita download em tempo de execução e em cada container).
RUN for i in 1 2 3 4 5; do \
      python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; E()(['ok'])" \
      && break || (echo "download do modelo falhou, tentando de novo ($i)"; sleep 10); \
    done; true

COPY . .
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
