FROM python:3.11-slim-bookworm
WORKDIR /app
COPY feed_food_folders.py importer_service.py ./
RUN useradd -r -u 10002 importer && mkdir -p /app/state && chown importer:importer /app/state
USER importer
EXPOSE 8092
ENV PYTHONUNBUFFERED=1
CMD ["python","-u","/app/importer_service.py"]
