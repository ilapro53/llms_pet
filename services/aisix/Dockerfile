FROM api7/aisix:latest

COPY entrypoint.sh /entrypoint.sh

USER root
RUN mkdir -p /home/aisix && chown aisix:aisix /home/aisix && \
    chmod 755 /entrypoint.sh && \
    apt-get update && apt-get install -y --no-install-recommends \
        python3 ca-certificates curl && \
    curl -1sLf 'https://artifacts-cli.infisical.com/setup.deb.sh' | bash && \
    apt-get install -y infisical && \
    rm -rf /var/lib/apt/lists/*
USER aisix
ENV HOME=/home/aisix

ENTRYPOINT ["/entrypoint.sh"]
