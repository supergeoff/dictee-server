# `docker compose` (plugin) ou `docker-compose` (binaire seul) selon ce que la machine fournit.
COMPOSE ?= $(shell docker compose version >/dev/null 2>&1 && echo "docker compose" || echo "docker-compose")

.PHONY: check-s2s-version down integration s2s-check test

check-s2s-version:
	@test -n "$(S2S_REF)" || { echo "S2S_REF est requise : la valeur de S2S_REF dans les args du compose dictee de la plateforme (S2S_REF=<ref> make s2s-check)" >&2; exit 1; }

# Construit l'image s2s, valide conversation.yaml dedans, puis construit le relais (s2s/gate) et lance ses tests dans son image.
# Les variables {env: ...} du YAML reçoivent des valeurs factices : la validation ne contacte aucun service.
s2s-check: check-s2s-version
	docker build --build-arg S2S_REF=$(S2S_REF) -t conversation-check s2s
	docker run --rm --entrypoint python \
		-e LITELLM_URL=http://llm.invalid/v1 -e CONVERSATION_LITELLM_KEY=test -e CRISPASR_API_KEY=test \
		-v $(PWD)/s2s/conversation.yaml:/config/conversation.yaml:ro \
		conversation-check -c "from speech_to_speech.config import load_config, validate_config; validate_config(load_config('/config/conversation.yaml')); print('Configuration valide')"
	# Le VAD silero se charge par torch.jit.load au démarrage : une image dont torch ne l'a plus ne démarre pas.
	docker run --rm --entrypoint python conversation-check -c "import torch; assert hasattr(torch.jit, 'load'), 'torch.jit.load absent'; print('torch.jit.load présent, torch', torch.__version__)"
	docker build --target test -t conversation-gate-check s2s/gate
	docker run --rm conversation-gate-check

down:
	COMPOSE="$(COMPOSE)" blood run tools.main -- down

# Lance pytest dans l'image Docker : ffmpeg n'est pas installé sur le Mac et la CI utilise les mêmes commandes.
# ARGS est passé à pytest, avec des chemins relatifs à dictee/ : make test ARGS="tests/test_audio.py::test_name".
# Sans ARGS, toute la suite passe, comme dans la CI.
test:
	docker build --target test -t dictee-test dictee
	docker run --rm dictee-test uv run --frozen pytest -q $(ARGS)

# Demande CRISPASR_VERSION, la valeur du compose de la plateforme (CRISPASR_VERSION=<version> make integration), et, sans .env,
# PTTS_MODEL (hf://gradium/phonon-40m-fr@<commit>) et HF_TOKEN. Lance la stack complète avec les vrais modèles, attend
# /health (300 s au plus), puis joue les contrôles. La stack reste démarrée à la fin : `make down` l'arrête.
# Pour rejouer un seul contrôle sur la stack démarrée : blood run tools.main -- run --only hangup (--help).
integration:
	COMPOSE="$(COMPOSE)" blood run tools.main -- integration
