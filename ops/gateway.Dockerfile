FROM node:24-alpine AS dependencies
WORKDIR /app
COPY web/package*.json ./
RUN npm ci

FROM dependencies AS build
COPY web/ .
RUN npm run build && cp index.html dist/

FROM python:3.13-slim AS docdeps
WORKDIR /app
COPY ops/docs.txt ops/docs.txt
RUN python -m pip install --no-cache-dir -r ops/docs.txt
FROM docdeps AS handbook
COPY --from=dependencies /app/node_modules/mermaid/dist/mermaid.min.js web/node_modules/mermaid/dist/mermaid.min.js
COPY --from=dependencies /app/node_modules/mermaid/LICENSE /app/node_modules/mermaid/THIRD_PARTY_NOTICES web/node_modules/mermaid/
COPY --from=dependencies /app/node_modules/@fontsource-variable/inter/LICENSE web/node_modules/@fontsource-variable/inter/LICENSE
COPY ops/handbook ops/handbook
COPY mkdocs.yml .
COPY docs docs
RUN mkdocs build --strict

FROM nginx:alpine
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY --from=handbook /app/site/ /usr/share/nginx/html/docs/
COPY ops/nginx.conf /etc/nginx/conf.d/default.conf
