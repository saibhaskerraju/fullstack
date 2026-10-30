FROM node:22-bookworm-slim AS base

WORKDIR /app

ENV NEXT_TELEMETRY_DISABLED=1

COPY package.json package-lock.json ./


FROM base AS build

RUN npm ci --no-audit --no-fund

COPY app ./app
COPY components ./components
COPY lib ./lib
COPY public ./public
COPY proxy.ts ./proxy.ts
COPY next.config.ts ./next.config.ts
COPY tsconfig.json ./tsconfig.json
COPY postcss.config.mjs ./postcss.config.mjs
RUN npm run build


# Dev container / lint-hook target: full toolchain, deps baked at /app/node_modules and
# reachable from any cwd via /node_modules (Node walks up to the filesystem root).
FROM base AS dev

ENV NODE_ENV=development

# Runs as root: Windows bind mounts are root-owned, and fixer hooks (prettier --write) must write to them.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git make \
    && rm -rf /var/lib/apt/lists/* \
    && npm ci --no-audit --no-fund \
    && ln -s /app/node_modules /node_modules


FROM node:22-bookworm-slim AS runtime

WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
ENV HOSTNAME=0.0.0.0

COPY --from=build --chown=node:node /app/public ./public
RUN mkdir -p .next && chown node:node .next
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static

USER node

EXPOSE 3000

CMD ["node", "server.js"]
