FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt

COPY . /app/generation

RUN useradd --create-home --uid 10001 generation \
    && mkdir -p /app/output \
    && chown generation:generation /app/output

USER generation

ENTRYPOINT ["python", "-m", "generation.data_generation"]
