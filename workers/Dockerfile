FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
COPY agent_api/requirements.txt /tmp/agent_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt -r /tmp/agent_requirements.txt
COPY workers/ /src/workers/
COPY agents_platform/ /agents_platform/
COPY agents_platform/ /src/agents_platform/
COPY models/ /models/
COPY models/ /src/models/
ENV PYTHONPATH=/src:/agents_platform:/models
CMD ["python", "-m", "workers"]
