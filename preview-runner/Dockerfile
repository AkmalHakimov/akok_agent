FROM node:20-bookworm-slim

WORKDIR /runner

COPY preview-runner/entrypoint.sh /usr/local/bin/preview-entrypoint.sh
RUN chmod +x /usr/local/bin/preview-entrypoint.sh

ENV PORT=3000 \
    HOST=0.0.0.0

EXPOSE 3000

ENTRYPOINT ["/usr/local/bin/preview-entrypoint.sh"]
