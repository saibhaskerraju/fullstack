# syntax=docker/dockerfile:1

# The tools `task azure:setup` and `task infra:lint` need, so the host needs
# none of them. Checksums come from each release; change them with the version.
FROM alpine:3.22 AS download
ARG TARGETARCH
ARG GH_VERSION=2.107.0
ARG BICEP_VERSION=0.49.2
WORKDIR /download
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) bicep_arch=x64; \
        gh_sum=3ff57ee1d323cf8ccb836f8fa4e59b9490aec0ebf596478e90f2ddd796bbb270; \
        bicep_sum=0ab9de90c2493f206f8281bae74f9ee2d5ed3605548dab1adf41fef185e1f7c5 ;; \
      arm64) bicep_arch=arm64; \
        gh_sum=2aa49071b5cc4665ae6f3af7d513f874fa9a648daf0aa4107f0630444ffbca1f; \
        bicep_sum=48d8f152bd78c8848a41a07ac2d12b573306d9329fc961a85354a98a95cc275e ;; \
      *) echo "No tools for $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    name="gh_${GH_VERSION}_linux_${TARGETARCH}"; \
    wget -q -O gh.tar.gz "https://github.com/cli/cli/releases/download/v${GH_VERSION}/${name}.tar.gz"; \
    wget -q -O bicep "https://github.com/Azure/bicep/releases/download/v${BICEP_VERSION}/bicep-linux-${bicep_arch}"; \
    echo "${gh_sum}  gh.tar.gz" > sums; \
    echo "${bicep_sum}  bicep" >> sums; \
    sha256sum -c sums; \
    tar -xzf gh.tar.gz "${name}/bin/gh"; \
    mv "${name}/bin/gh" gh; \
    chmod 755 gh bicep

FROM mcr.microsoft.com/azure-cli:2.93.0
COPY --from=download /download/gh /download/bicep /usr/local/bin/
# Any user may write here: the task runs the container as the host's user, so
# that files it changes keep their owner. A volume keeps the sign-ins.
RUN mkdir -m 1777 /auth
ENV HOME=/auth \
    AZURE_CONFIG_DIR=/auth/azure \
    AZURE_BICEP_USE_BINARY_FROM_PATH=true \
    DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 \
    GH_CONFIG_DIR=/auth/gh \
    GH_NO_UPDATE_NOTIFIER=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
USER 1000:1000
WORKDIR /infra
CMD ["python3", "setup/setup.py"]
