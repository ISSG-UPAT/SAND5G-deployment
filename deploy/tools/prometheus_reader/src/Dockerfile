FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV CONFIG_FILE=conf.yaml
ENV OUTPUT_FILE=metrics_output.json

RUN useradd -m -u 10001 -s /usr/sbin/nologin promy

WORKDIR /home/promy

COPY app/ /home/promy/app/
COPY volumes/scripts /home/promy/scripts

RUN pip install --no-cache-dir -U pip \
    && pip install --no-cache-dir -r /home/promy/app/requirements.txt \
    && chmod +x /home/promy/scripts/entrypoint.sh \
    && chown -R promy:promy /home/promy

# USER 10001:10001
USER promy

ENTRYPOINT ["/home/promy/scripts/entrypoint.sh"]
