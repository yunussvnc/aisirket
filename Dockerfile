FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=build_ca \
    if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi; \
    pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY migrations migrations
COPY web web
# Stüdyo asistanı: cümle bölücü, format rehberleri ve örnek bölüm (yalnız metin/py)
COPY studio_engine/engine studio_engine/engine
COPY studio_engine/references studio_engine/references
COPY studio_episodes studio_episodes
COPY STUDIO_FOREIGN_FORMAT.md .
RUN chmod -R a+rX backend migrations web studio_engine studio_episodes STUDIO_FOREIGN_FORMAT.md
COPY --chmod=644 alembic.ini .
RUN groupadd --gid 1000 company \
    && useradd --uid 1000 --gid 1000 --create-home company \
    && mkdir -p /data/studio && chown company:company /data/studio
USER company
CMD ["uvicorn", "backend.api:app_from_env", "--factory", "--host", "0.0.0.0"]
