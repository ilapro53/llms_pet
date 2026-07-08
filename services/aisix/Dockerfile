FROM api7/aisix:latest

COPY entrypoint.sh /entrypoint.sh

USER root
RUN chmod 755 /entrypoint.sh && \
    apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates curl && \
    rm -rf /var/lib/apt/lists/*
USER aisix

# sync-providers.py is mounted at /scripts via docker-compose volume

ENTRYPOINT ["/entrypoint.sh"]
