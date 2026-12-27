FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
RUN useradd --system --uid 10001 --no-create-home app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
# Settings refuse to load without these; the values only exist for this build step.
RUN SECRET_KEY=collectstatic \
    JWT_SECRET=collectstatic-collectstatic-collectstatic \
    PAYMENT_MANAGER_SERVICE_TOKEN=collectstatic-collectstatic-collectstatic \
    python manage.py collectstatic --noinput \
 && mkdir -p media private \
 && chown app:app media private

USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
