FROM debian:trixie-20261020-slim AS build

ARG BLOOD_VERSION=0.0.27
ARG BLOOD_SHA256_AMD64=cf8ed8424b7a6bf28425c3464ba9f4d4c005bd0a3c424a14df612ece0e28878a
ARG BLOOD_SHA256_ARM64=ad4bcbe4fe12e65ca046b0d20f3ee0da6071c7149c9a466cf1626da9133971a8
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
    '    toolchain: "0.0.27"' \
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
RUN blood test gate \
    && blood build gate.main --release --target "$(uname -m)-linux-musl" -o /usr/local/bin/gate


FROM alpine:3.23.2 AS runtime

RUN adduser -D -H -u 10001 gate
COPY --from=build /usr/local/bin/gate /usr/local/bin/gate

USER gate
EXPOSE 8080
CMD ["gate"]
