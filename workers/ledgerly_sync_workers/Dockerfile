FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
COPY agent_api/requirements.txt /tmp/agent_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt -r /tmp/agent_requirements.txt
COPY workers/ /src/workers/
COPY ledger_api/ /src/ledger_api/
COPY agents_platform/ /src/agents_platform/
COPY models/ /src/models/
ENV PYTHONPATH=/src
ENV MODELS_DIR=/src/models
CMD ["python", "-m", "workers.ledgerly_sync_workers"]
