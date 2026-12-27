FROM python:3.12-slim
WORKDIR /src
COPY ledger_api/requirements.txt /tmp/ledger_requirements.txt
RUN pip install --no-cache-dir -r /tmp/ledger_requirements.txt
COPY ledger_api/ /src/ledger_api/
COPY models/ /src/models/
ENV PYTHONPATH=/src
ENV MODELS_DIR=/src/models
EXPOSE 8000
CMD ["sh", "-c", "python ledger_api/manage.py migrate --noinput && python ledger_api/manage.py sync_ledgerly && python ledger_api/manage.py runserver 0.0.0.0:8000"]
