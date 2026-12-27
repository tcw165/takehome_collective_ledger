FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
COPY agent_api/requirements.txt /tmp/agent_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt -r /tmp/agent_requirements.txt
COPY agent_api/ /src/agent_api/
COPY agents_platform/ /agents_platform/
COPY agents_platform/ /src/agents_platform/
COPY models/ /models/
COPY models/ /src/models/
ENV PYTHONPATH=/src:/agents_platform:/models
EXPOSE 8010
CMD ["uvicorn", "agent_api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8010"]
