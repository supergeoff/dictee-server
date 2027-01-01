FROM debian:trixie-20261218-slim AS build

ARG BLOOD_VERSION=0.0.28
ARG BLOOD_SHA256_AMD64=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b
ARG BLOOD_SHA256_ARM64=657610f36a2c0b04148a651f2f1308f58ef304e11f2991a4b7e0ad2207db1bce
# TARGETARCH est posé par BuildKit ; sans lui (builder classique), on lit l'architecture du système.
ARG TARGETARCH

RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      amd64) ARCH=x86_64; EXPECTED="${BLOOD_SHA256_AMD64}" ;; \
      arm64) ARCH=arm64; EXPECTED="${BLOOD_SHA256_ARM64}" ;; \
      *) echo "architecture non prise en charge" >&2; exit 1 ;; \
    esac; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates clang curl git libc6-dev lld musl-dev; \
    rm -rf /var/lib/apt/lists/*; \
    curl -fsSL -o /tmp/blood.tar.gz "https://github.com/anomalyco/blood/releases/download/v${BLOOD_VERSION}/blood-${BLOOD_VERSION}-linux-${ARCH}.tar.gz"; \
    echo "${EXPECTED}  /tmp/blood.tar.gz" | sha256sum -c -; \
    mkdir -p /opt/blood; \
    tar -xzf /tmp/blood.tar.gz -C /opt/blood; \
    rm /tmp/blood.tar.gz

ENV PATH=/opt/blood:${PATH}

# Le contexte n'est que ce dossier : l'espace de travail du dépôt est refait ici pour ce seul paquet.
WORKDIR /work
RUN printf '%s\n' \
    'Workspace {' \
    '    members: ["gate"]' \
    '    toolchain: "0.0.28"' \
    '    grants: [' \
    '        Grant { source: .Blood, via: ["http", "schedule"], caps: [.Clock] }' \
    '        Grant { source: .Blood, via: ["http", "tls.io"], caps: [.Fs, .Net] }' \
    '        Grant { source: .Blood, via: ["http", "tls"], caps: [.Fs] }' \
    '    ]' \
    '}' > workspace.blood
COPY package.lock ./
COPY package.blood gate/
RUN blood pkg fetch
COPY src gate/src
RUN blood test gate --skip-tag verify \
    && blood build gate.main --release --target "$(uname -m)-linux-musl" -o /usr/local/bin/gate


FROM alpine:3.25.1 AS runtime

RUN adduser -D -H -u 10001 gate
COPY --from=build /usr/local/bin/gate /usr/local/bin/gate

USER gate
EXPOSE 8080
CMD ["gate"]
