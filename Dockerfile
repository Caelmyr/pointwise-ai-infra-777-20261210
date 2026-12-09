FROM python:3.11-slim
WORKDIR /app
COPY src src
COPY sample_data sample_data
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
CMD ["python3", "-m", "axisreceipt", "--db", "/data/assembly.sqlite", "serve", "--host", "0.0.0.0", "--port", "8080"]
