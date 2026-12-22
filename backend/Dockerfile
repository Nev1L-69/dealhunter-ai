FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ARG DH_INSTALL_TRANSLATOR=1
ENV DH_TRANSLATOR_DIR=/srv/models/zle-de
COPY backend/app/providers/translation.py /tmp/translation.py
RUN if [ "$DH_INSTALL_TRANSLATOR" = 1 ]; then python /tmp/translation.py --optional; fi
COPY backend .
COPY fixtures /srv/fixtures
USER 10001
CMD ["sh","-c","alembic upgrade head && python -m app.seed && exec uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --no-access-log"]
