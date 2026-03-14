FROM python:3.12-slim

WORKDIR /app

# Install deps first (layer cache)
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

EXPOSE 8080

CMD ["python", "server.py"]