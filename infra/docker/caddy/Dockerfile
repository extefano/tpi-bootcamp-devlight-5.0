# Caddy con el módulo replace-response (inyecta los tags de la PWA en el <head> de Streamlit).
FROM caddy:2.10-builder AS builder
RUN xcaddy build --with github.com/caddyserver/replace-response

FROM caddy:2.10-alpine
COPY --from=builder /usr/bin/caddy /usr/bin/caddy
