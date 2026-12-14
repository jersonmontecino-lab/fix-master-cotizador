FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY servicio/ servicio/
COPY interfaz/ interfaz/
COPY corpus/ corpus/
COPY prompts/ prompts/
USER 1000
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/salud', timeout=2)"
CMD ["python", "-m", "uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
