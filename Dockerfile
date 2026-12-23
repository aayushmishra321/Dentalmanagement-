FROM python:3.11.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home --uid 10001 clinic
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=clinic:clinic . .
RUN mkdir -p /app/media /app/staticfiles && chown clinic:clinic /app/media /app/staticfiles
USER clinic
EXPOSE 8000
CMD ["gunicorn", "dentalmanagement.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60"]
