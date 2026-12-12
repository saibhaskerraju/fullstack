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
# >>> layer:api
COPY proxy.ts ./proxy.ts
# <<< layer:api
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


# End-to-end test runner. The browser comes from Playwright's own CLI, so its
# version is taken from @playwright/test in package-lock.json and cannot drift
# out of step with the tests. Only Chromium is installed, because
# playwright.config.ts declares a single chromium project; an app that adds a
# firefox or webkit project must install it here too.
FROM base AS e2e

RUN npm ci --no-audit --no-fund \
    && ln -s /app/node_modules /node_modules \
    && npx playwright install --with-deps chromium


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

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then((r) => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]

CMD ["node", "server.js"]
