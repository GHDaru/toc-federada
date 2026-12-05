# Imagem do serviço toc-api (spec 013, contrato de descritores §2.1; ADR 0020, decisão 5).
#
# Contexto de build: apps/api (o job `imagem` da CI faz `docker build -f apps/api/Dockerfile apps/api`).
# Regras, cada uma conferida por tests/contrato/test_descritores_de_deploy.py:
# - base Python slim na versão que o pyproject exige (>=3.11);
# - dependências por `uv sync --frozen --no-dev`: o grupo de desenvolvimento não entra;
# - usuário sem privilégio;
# - nenhum `.env*` copiado (o .dockerignore exclui, e nenhum COPY os cita);
# - comando com `exec`, para o código 78 da recusa de arranque chegar à plataforma;
# - nenhuma migração no arranque: a migração de produção é do dono (data-model §3.4).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

RUN pip install --no-cache-dir uv==0.10.9

WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src ./src
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 toc
USER toc

ENV PATH="/app/.venv/bin:${PATH}"
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
