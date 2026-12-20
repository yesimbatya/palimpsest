FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-postgres.txt && mkdir -p /private && chown 10001 /private
COPY engine engine
COPY docs/model docs/model
COPY data data
COPY web/out web/out
COPY manage.py .
USER 10001
ENV PAL_HOME=/private
CMD ["python","-m","uvicorn","engine.api:create","--factory","--host","0.0.0.0","--port","8080"]
