# Frontend: Next.js on port 3000

# --- Stage 1: install packages and build ---
FROM node:22-slim AS builder
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# The /api rewrite in next.config.ts is fixed at BUILD time, so changing this
# address means rebuilding. "backend" is the service name in docker-compose.yml.
ARG API_URL=http://backend:8000
ENV API_URL=$API_URL
RUN npm run build

# --- Stage 2: only what is needed to run ---
FROM node:22-slim
WORKDIR /app

ENV NODE_ENV=production
ENV HOSTNAME=0.0.0.0
ENV PORT=3000

COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
COPY --from=builder --chown=node:node /app/public ./public

USER node
EXPOSE 3000
CMD ["node", "server.js"]
