# Runs CodeQL on this app's code (compose.codeql.yml). Node and Python are what
# CodeQL needs to read TypeScript and Python; the app itself is never started.
FROM node:22-bookworm-slim

ARG CODEQL_VERSION=2.27.7
ARG CODEQL_SHA256=3305b7323394d5a0e31b1804bdb6869ecb79417d14b8a7d1ae66e5fdc347ff60

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# The languages left out are ones this template has no code in: they are half the size.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl python3 \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /tmp/codeql.tar.gz \
        "https://github.com/github/codeql-action/releases/download/codeql-bundle-v${CODEQL_VERSION}/codeql-bundle-linux64.tar.gz" \
    && echo "${CODEQL_SHA256}  /tmp/codeql.tar.gz" | sha256sum -c - \
    && tar -xzf /tmp/codeql.tar.gz -C /opt \
        --exclude='codeql/cpp' --exclude='codeql/csharp' --exclude='codeql/go' \
        --exclude='codeql/java' --exclude='codeql/ruby' --exclude='codeql/rust' \
        --exclude='codeql/swift' \
        --exclude='codeql/qlpacks/codeql/cpp-*' --exclude='codeql/qlpacks/codeql/csharp-*' \
        --exclude='codeql/qlpacks/codeql/go-*' --exclude='codeql/qlpacks/codeql/java-*' \
        --exclude='codeql/qlpacks/codeql/ruby-*' --exclude='codeql/qlpacks/codeql/rust-*' \
        --exclude='codeql/qlpacks/codeql/swift-*' \
    && rm /tmp/codeql.tar.gz

ENV PATH="/opt/codeql:${PATH}"
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["python3", "codeql/scan.py"]
