FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt
COPY workers/ /src/workers/
COPY ledger_api/ /src/ledger_api/
COPY models/ /src/models/
ENV PYTHONPATH=/src
ENV DJANGO_SETTINGS_MODULE=workers.ledgerly_sync_workers.settings.django_settings
ENV MODELS_DIR=/src/models
CMD ["python", "-m", "workers.ledgerly_sync_workers"]
