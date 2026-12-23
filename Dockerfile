FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EDEN_LOG_LEVEL=WARNING

WORKDIR /app
COPY eden/ ./eden/
COPY main.py ./main.py

RUN useradd --create-home --uid 10001 eden
USER eden

ENTRYPOINT ["python", "-m", "eden"]
CMD ["demo"]
