FROM debian:trixie-20261218-slim AS build

ARG BLOOD_VERSION=0.0.28
ARG BLOOD_SHA256_AMD64=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b
ARG BLOOD_SHA256_ARM64=657610f36a2c0b04148a651f2f1308f58ef304e11f2991a4b7e0ad2207db1bce
# TARGETARCH est posé par BuildKit ; sans lui (builder classique), on lit l'architecture du système.
ARG TARGETARCH
# Le jeu d'instructions visé sur amd64 : AVX2 par défaut, `x86-64-v4` pour un serveur qui a AVX-512.
ARG BLOOD_CPU=x86-64-v3

RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      amd64) ARCH=x86_64; EXPECTED="${BLOOD_SHA256_AMD64}" ;; \
      arm64) ARCH=arm64; EXPECTED="${BLOOD_SHA256_ARM64}" ;; \
      *) echo "architecture non prise en charge" >&2; exit 1 ;; \
    esac; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates clang curl ffmpeg git libc6-dev lld; \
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
    '    members: ["dictee"]' \
    '    toolchain: "0.0.28"' \
    '    grants: [' \
    '        Grant { source: .Blood, via: ["http", "schedule"], caps: [.Clock] }' \
    '    ]' \
    '}' > workspace.blood
COPY package.lock ./
COPY package.blood dictee/
RUN blood pkg fetch
COPY assets dictee/assets
COPY src dictee/src
# Seul rejeu automatique avant la production : un test en échec arrête la construction. `BLOOD_CPU` ne vaut que pour le
# binaire livré, sur amd64 : ailleurs, le compilateur garde son processeur par défaut.
RUN set -eu; \
    cpu="${BLOOD_CPU}"; \
    unset BLOOD_CPU; \
    blood test dictee --skip-tag verify; \
    if [ "${TARGETARCH:-$(dpkg --print-architecture)}" = amd64 ]; then export BLOOD_CPU="${cpu}"; fi; \
    blood build dictee.main --release -o /usr/local/bin/dictee


FROM debian:trixie-20261218-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin dictee \
    && mkdir -p /data \
    && chown dictee:dictee /data
COPY --from=build /usr/local/bin/dictee /usr/local/bin/dictee

USER 10001
EXPOSE 8000
CMD ["dictee"]
