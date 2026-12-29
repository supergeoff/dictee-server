FROM debian:trixie-20261020-slim AS build

ARG BLOOD_VERSION=0.0.25
ARG BLOOD_SHA256_AMD64=0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84
ARG BLOOD_SHA256_ARM64=68a0dd09f4386ee8a39c4120857e015fc94afa1830ca98341bb7a0fb294b2249
# TARGETARCH est posé par BuildKit ; sans lui (builder classique), on lit l'architecture du système.
ARG TARGETARCH

RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      amd64) ARCH=x86_64; EXPECTED="${BLOOD_SHA256_AMD64}" ;; \
      arm64) ARCH=arm64; EXPECTED="${BLOOD_SHA256_ARM64}" ;; \
      *) echo "architecture non prise en charge" >&2; exit 1 ;; \
    esac; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates clang curl git libc6-dev lld; \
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
    '    toolchain: "0.0.25"' \
    '    grants: [' \
    '        Grant { via: ["http", "schedule"], caps: [.Clock] }' \
    '        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }' \
    '    ]' \
    '}' > workspace.blood
COPY package.lock ./
COPY package.blood dictee/
RUN blood pkg fetch
COPY src dictee/src
RUN blood build dictee.main --release -o /usr/local/bin/dictee


FROM debian:trixie-20261020-slim AS crispasr

# Le binaire `crispasr` sert la dictée en direct : dictee le lance par son nom, une fois par session. La version vient
# du compose (build.args) et n'est répétée nulle part ailleurs ; le schéma est celui de crispasr/Dockerfile.
ARG CRISPASR_VERSION
# TARGETARCH est posé par BuildKit ; sans lui (builder classique), on lit l'architecture du système.
ARG TARGETARCH

RUN set -eu; \
    test -n "${CRISPASR_VERSION:-}" || { echo "CRISPASR_VERSION est requis (build arg)" >&2; exit 1; }; \
    DEB_ARCH="${TARGETARCH:-$(dpkg --print-architecture)}"; \
    case "${DEB_ARCH}" in \
      amd64) ARCH=x86_64 ;; \
      arm64) ARCH=arm64 ;; \
      *) echo "architecture non prise en charge : '${DEB_ARCH}'" >&2; exit 1 ;; \
    esac; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl jq; \
    rm -rf /var/lib/apt/lists/*; \
    ASSET="crispasr-linux-${ARCH}.tar.gz"; \
    BASE="https://github.com/CrispStrobe/CrispASR/releases/download/v${CRISPASR_VERSION}"; \
    API="https://api.github.com/repos/CrispStrobe/CrispASR/releases/tags/v${CRISPASR_VERSION}"; \
    EXPECTED="$(curl -fsSL "${API}" | jq -r --arg name "${ASSET}" '.assets[] | select(.name == $name) | .digest' | sed 's/^sha256://')"; \
    test -n "${EXPECTED}" || { echo "empreinte introuvable pour ${ASSET}" >&2; exit 1; }; \
    curl -fsSL -o "/tmp/${ASSET}" "${BASE}/${ASSET}"; \
    echo "${EXPECTED}  /tmp/${ASSET}" | sha256sum -c -; \
    mkdir -p /opt/crispasr; \
    tar -xzf "/tmp/${ASSET}" -C /opt/crispasr --strip-components=1; \
    rm -f "/tmp/${ASSET}"


FROM debian:trixie-20261020-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Le binaire charge ses bibliothèques partagées (openblas, gomp) depuis son propre dossier.
ENV PATH=/opt/crispasr:${PATH} \
    LD_LIBRARY_PATH=/opt/crispasr

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin dictee \
    && mkdir -p /data \
    && chown dictee:dictee /data
COPY --from=crispasr /opt/crispasr /opt/crispasr
COPY --from=build /usr/local/bin/dictee /usr/local/bin/dictee

USER 10001
EXPOSE 8000
CMD ["dictee"]
