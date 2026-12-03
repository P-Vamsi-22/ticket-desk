# syntax=docker/dockerfile:1
# Ticket UI — multi-stage build (Day 18).
#   build:   Node installs exact deps (npm ci) and builds the static site
#   runtime: nginx serves dist/ and forwards /api/* to the API container (same origin, no CORS)

FROM node:22-alpine AS build
WORKDIR /ui
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
# Vite bakes the API base URL into the JS at build time. "/api" = through nginx below.
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:1.27-alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
