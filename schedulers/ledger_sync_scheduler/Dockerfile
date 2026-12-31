FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
COPY agent_api/requirements.txt /tmp/agent_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt -r /tmp/agent_requirements.txt
COPY schedulers/ /src/schedulers/
COPY agents_platform/ /src/agents_platform/
ENV PYTHONPATH=/src
CMD ["python", "-m", "schedulers.ledger_sync_scheduler"]
