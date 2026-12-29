FROM debian:trixie-20261020-slim AS build

ARG BLOOD_VERSION=0.0.26
ARG BLOOD_SHA256_AMD64=48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6
ARG BLOOD_SHA256_ARM64=5dfb7513c951b806aa32caf6c2bfedefd07e509571634624f5f27062ad219870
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
    '    toolchain: "0.0.26"' \
    '    grants: [' \
    '        Grant { via: ["http", "schedule"], caps: [.Clock] }' \
    '        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }' \
    '        Grant { via: ["http", "tls"], caps: [.Fs] }' \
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
