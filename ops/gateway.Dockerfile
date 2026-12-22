FROM node:24-alpine AS dependencies
WORKDIR /app
COPY web/package*.json ./
RUN npm ci
FROM dependencies AS build
COPY web/ .
RUN npm run build && cp index.html dist/
FROM nginx:alpine
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY ops/nginx.conf /etc/nginx/conf.d/default.conf
