# =====================================================================
# Multi-stage Dockerfile for the web client
#
# Stage 1 "build": a small Alpine image collects ONLY the files the site
#                  needs into /site (and could minify them).
# Stage 2 "final": nginx on Alpine serves /site. The build tools of
#                  stage 1 are NOT inside the final image -> small image.
#
# Build:  docker build -t webgis-client:1.0 ./client
# Run:    docker run -p 8081:80 webgis-client:1.0
# =====================================================================

# ---------- Stage 1: build ----------
FROM alpine:3.20 AS build
WORKDIR /site
COPY index.html style.css app.js ./
COPY data/ ./data/
# gzip copies so nginx can send smaller files (gzip_static in nginx.conf)
RUN find . -type f \( -name '*.js' -o -name '*.css' -o -name '*.html' -o -name '*.geojson' \) \
      -exec gzip -k -9 {} \;

# ---------- Stage 2: final ----------
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /site /usr/share/nginx/html
EXPOSE 80
