FROM python:3.12-slim
WORKDIR /app
COPY ledger_api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ledger_api/ .
COPY ledger_api/ /src/ledger_api/
COPY models/ /models/
COPY models/ /src/models/
ENV PYTHONPATH=/src:/app:/models
ENV MODELS_DIR=/models
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py sync_ledgerly && python manage.py runserver 0.0.0.0:8000"]
