FROM python:3.12-slim
WORKDIR /app
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
COPY agent_api/requirements.txt /tmp/agent_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt -r /tmp/agent_requirements.txt
COPY workers/ .
COPY agents_platform/ /agents_platform/
COPY models/ /models/
ENV PYTHONPATH=/app:/agents_platform:/models
CMD ["python", "main.py"]
