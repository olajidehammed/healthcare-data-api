FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 api && mkdir /app/data && chown api:api /app/data
COPY app.py seed.py ./
USER api
ENV API_DB=/app/data/visits.sqlite
EXPOSE 8000
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
