# dictee-server : design

- **Date** : 31 octobre 2026
- **Statut** : design validé partie par partie le 31 octobre 2026
- **Mise à jour** : 1er novembre 2026, avec les tâches enregistrées, le découpage en morceaux et la dictée en direct, livrés et décrits ci-dessous.
- **Mise à jour** : 29 novembre 2026, à la sortie de NeMo-Speech.cpp. Les sections 3 à 8 décrivent les moteurs par rôle (CrispASR pour la transcription, un serveur de voix compatible OpenAI pour la synthèse), dont l'histoire est dans `../../archive/2026-11-28-moteurs-audio-design.md`. Les sections 2 et 9 à 12 et l'annexe A, qui racontaient la première mise en service, ont été retirées.
- **Mise à jour** : 2 janvier 2027, avec le moteur de transcription intégré (blood-stt) et le retrait de la reformulation, décrits dans `../../archive/2027-01-01-moteur-blood-design.md`.
- **Dépôt** : `supergeoff/dictee-server`, public

## 1. Objet

dictee devient le point d'entrée unique des besoins audio, et sert trois usages.

| Usage | Appelant typique |
|---|---|
| Transcription longue avec locuteurs | L'app Android dictee, pour les enregistrements du MECHEN V05 |
| Transcription rapide brute | La dictée d'Open WebUI et Dictate, qui fait sa propre reformulation |
| Synthèse vocale rapide en français | La lecture à voix haute et le mode appel d'Open WebUI |

Le mode appel d'Open WebUI ne demande pas de moteur de conversation : il enchaîne une transcription rapide et une synthèse vocale rapide, deux routes que dictee sert déjà.

Chaque utilisateur règle son espace sur une petite page de configuration, protégée par un fournisseur OIDC.

## 3. Décisions

| Sujet | Décision |
|---|---|
| Moteurs | Chaque rôle audio passe par un moteur que le `.env` nomme : `STT_ENGINE` pour la transcription de fichier et les locuteurs, `LIVE_ENGINE` pour la dictée en direct et `TTS_ENGINE` pour la synthèse vocale. Les routes ne dépendent d'aucun moteur en particulier. Les moteurs livrés, qui sont aussi les valeurs par défaut et les seules admises, sont `blood` (la bibliothèque `ears` de blood-stt, dans le processus de dictee) pour les deux premiers rôles et `openai` (un serveur de voix compatible avec `POST /v1/audio/speech`) pour le troisième. La spec du 1er janvier 2027 raconte ce choix et ses mesures. |
| Transcription | Cohere Transcribe 2 Nano pour les fichiers et les réunions, morceau par morceau (section 6.1), et TinyASR pour la dictée en direct (section 5.7). silero repère la voix. |
| Locuteurs | Nemotron 3 Diarization, qui écoute toute la réunion avant que Cohere écrive chaque tour de parole (section 6.3). |
| Synthèse vocale | phonon-40m-fr, servi par ptts (`ghcr.io/gradium-ai/ptts-openai-server`), avec `Lucien` pour voix par défaut. |
| Quantization | Q4_K_M pour Cohere, q8_0 pour Nemotron, `q8` pour phonon (`PTTS_QUANT`). |
| Glossaire | Le moteur ne reçoit jamais le glossaire de l'appelant. dictee remplace lui-même, après la transcription, chaque variante entendue d'un terme par ce terme (section 6.1). |
| Utilisateurs | Un espace par compte du fournisseur d'identité, sans configuration globale gérée par un admin. |
| API | Compatible OpenAI. Toute transcription de fichier sans `stream` est une tâche enregistrée dans la base de dictee : elle survit à la coupure du client et au redémarrage de dictee, elle se lance en arrière-plan avec `background=true`, et un envoi identique rejoint la tâche existante (sections 5.6 et 6.1). |
| Dictée en direct | Une connexion WebSocket sur `/v1/realtime?intent=transcription`, au format du Realtime d'OpenAI en mode transcription, pour le texte brut seulement (section 5.7). |
| Conservation | dictee garde l'audio d'une tâche jusqu'à sa fin et son texte 24 heures après. Le texte progressif (`stream=true`) et la dictée en direct ne sont pas enregistrés (section 7.3). |
| Dépôt | Public, sans rien de personnel dans le code. |
| Construction | La plateforme de déploiement construit `dictee` depuis ce dépôt, en contexte git sur `main`. Le serveur de voix vient d'une image publiée, à tag explicite. Le dossier `crispasr/` reste dans le dépôt comme repli, que dictee n'utilise pas. |
| Identité Open WebUI | L'en-tête `X-OpenWebUI-User-Email`, accepté seulement avec la clé de service d'Open WebUI. Le jeton signé d'Open WebUI remplacerait cet en-tête et casserait l'attribution des appels par la passerelle, donc il reste inactif. |

## 4. Architecture et déploiement

### 4.1 Compose

Le compose de production vit hors du dépôt. Le dépôt n'en garde pas de copie, seulement `compose.integration.yaml`, un compose de test autonome qui reprend ses services et ses limites. Le compose suit quelques conventions : `restart: unless-stopped` (`"no"` pour un service d'initialisation), `env_file: .env` sur chaque service, `expose` au lieu de `ports`, tags explicites, volumes nommés en bas par ordre alphabétique.

| Service | Rôle | Construction | Mémoire | Réseaux |
|---|---|---|---|---|
| `dictee-models` | Télécharge les modèles de transcription dans le volume (`dictee pull-models`), puis s'arrête | Image de dictee | 512 Mo | Réseau du compose |
| `phonon` | Serveur de voix : ptts avec phonon-40m-fr, sans authentification | Image `ghcr.io/gradium-ai/ptts-openai-server`, tag explicite | 768 Mo | Réseau du compose |
| `dictee` | API compatible OpenAI, clés, réglages, page, conversion audio, tâches, transcription, dictée en direct, glossaire | Contexte git `#main:dictee` | 3 Go dans le compose de test, à mesurer sur le serveur | Réseau du compose et réseau du proxy |

Le tableau reprend les noms de service du compose de test. Le compose de production porte aussi les services `conversation` et `conversation-gate` du mode appel d'Open WebUI, que `s2s/README.md` décrit.

`dictee` démarre quand `dictee-models` s'est terminé avec succès (`service_completed_successfully`) et que `phonon` est démarré (`service_started`) : l'image de phonon n'a ni `curl`, ni `wget`, ni Python, donc aucun healthcheck ne peut y tourner. Le serveur de voix n'a pas d'authentification : il n'est joignable que sur le réseau du compose.

Volumes : `dictee-data` porte la base SQLite de dictee et, le temps d'une tâche, son audio (section 4.7). `dictee-models` porte les modèles, que `dictee` monte en lecture seule. `phonon-cache` garde le modèle de voix téléchargé, pour que le serveur de voix ne le retélécharge pas à chaque démarrage.

### 4.2 Image de dictee

`dictee/Dockerfile` compile le programme avec Blood et la dépendance `ears`, épinglée à un commit de `forktheseguys/blood-stt`, puis le copie dans une image Debian slim qui porte ffmpeg et tourne sous un utilisateur non root. L'argument `BLOOD_CPU` choisit le jeu d'instructions sur amd64 : AVX2 par défaut, `x86-64-v4` pour un serveur qui a AVX-512.

### 4.3 Modèles

`dictee pull-models` télécharge chaque modèle dans `MODEL_DIR` (`/models/current` par défaut) sous un nom stable et vérifie son empreinte SHA-256. Une variable manquante arrête la commande en la nommant. Le compose donne une valeur par défaut à chaque adresse, qui porte une révision, et à chaque empreinte.

| Fichier | Variables | Modèle |
|---|---|---|
| `asr.gguf` | `ASR_MODEL_URL`, `ASR_MODEL_SHA256` | `cohere-transcribe-2.0-nano-Q4_K_M.gguf` du dépôt `handy-computer/cohere-transcribe-2.0-nano-gguf` |
| `diar.gguf` | `DIAR_MODEL_URL`, `DIAR_MODEL_SHA256` | `Nemotron-3-Diarization.q8_0.gguf` du dépôt `nvidia/Nemotron-3-Diarization` |
| `vad.onnx.gz` | `VAD_MODEL_URL`, `VAD_MODEL_SHA256` | `silero_vad.onnx.gz` du dépôt `TelegramMessenger/TinyASR` |
| `live-fr.tzf.gz` | `LIVE_FR_MODEL_URL`, `LIVE_FR_MODEL_SHA256` | `fr-de.tzf.gz` du même dépôt |
| `live-en.tzf.gz` | `LIVE_EN_MODEL_URL`, `LIVE_EN_MODEL_SHA256` | `en-es-it-pt.tzf.gz` du même dépôt |

Un fichier déjà présent et conforme n'est pas retéléchargé : un redéploiement ne dépend donc pas de Hugging Face quand les modèles sont dans le volume. dictee ouvre les modèles avant d'écouter et les partage en lecture entre les requêtes. Un fichier absent ou refusé arrête le démarrage avec `startup error: <fichier> : <raison>`.

Le serveur de voix télécharge lui-même phonon-40m-fr, au commit que `PTTS_MODEL` épingle (`hf://gradium/phonon-40m-fr@<commit>`). Il lui faut `HF_TOKEN`, parce que le dépôt Hugging Face du modèle demande d'accepter ses conditions d'accès.

### 4.4 Réglages des moteurs

`STT_THREADS` (4 par défaut) borne les fils d'un même calcul. Une réunion en prend la moitié, arrondie à l'unité supérieure, pour qu'une dictée courte garde de la place. La dictée en direct utilise 2 fils au plus. Le serveur de voix reçoit `PTTS_MODEL`, `PTTS_LANG` (`fr`) et `PTTS_QUANT` (`q8`).

### 4.5 Variables du `.env`

Le `.env` reste sur la plateforme de déploiement, trié par ordre alphabétique.

| Variable | Service | Rôle |
|---|---|---|
| `ASR_MODEL_URL`, `ASR_MODEL_SHA256` | dictee-models | Adresse et empreinte du modèle de transcription |
| `DB_PATH` | dictee | Base SQLite, `/data/dictee.db` par défaut |
| `DEFAULT_VOICE` | dictee | Voix par défaut, `Lucien` |
| `DIAR_MODEL_URL`, `DIAR_MODEL_SHA256` | dictee-models | Adresse et empreinte du modèle de locuteurs |
| `HF_TOKEN` | phonon | Jeton Hugging Face du téléchargement de phonon-40m-fr |
| `LIVE_EN_MODEL_URL`, `LIVE_EN_MODEL_SHA256` | dictee-models | Adresse et empreinte du second modèle du direct |
| `LIVE_ENGINE` | dictee | Moteur de la dictée en direct, `blood` |
| `LIVE_FR_MODEL_URL`, `LIVE_FR_MODEL_SHA256` | dictee-models | Adresse et empreinte du premier modèle du direct |
| `LIVE_MAX_SESSIONS` | dictee | Sessions de dictée en direct ouvertes en même temps, 2 par défaut ; au-delà, la connexion reçoit l'erreur de saturation |
| `LONG_AUDIO_SECONDS` | dictee | Seuil d'une transcription longue, 600 par défaut |
| `MAX_QUEUED_LONG` | dictee | Tâches longues en attente, en plus de celle qui tourne, 3 par défaut ; au-delà, l'envoi reçoit 429 `long_audio_busy` |
| `MAX_UPLOAD_MB` | dictee | Taille maximale d'un fichier envoyé, 300 par défaut |
| `MODEL_DIR` | dictee, dictee-models | Dossier des modèles, `/models/current` par défaut |
| `OIDC_CLIENT_ID` | dictee | Client OIDC de la page |
| `OIDC_CLIENT_SECRET` | dictee | Secret de ce client |
| `OIDC_ISSUER` | dictee | Adresse du fournisseur d'identité, par exemple `https://id.example.com` |
| `OPENWEBUI_SERVICE_KEY` | dictee | Clé de service d'Open WebUI |
| `PTTS_MODEL`, `PTTS_LANG`, `PTTS_QUANT` | phonon | Modèle de voix épinglé à un commit, langue et quantization |
| `PUBLIC_URL` | dictee | Adresse publique de dictee, par exemple `https://dictee.example.com`, pour le retour de connexion |
| `SESSION_SECRET` | dictee | Signe le cookie de session |
| `STT_ENGINE` | dictee | Moteur de la transcription de fichier et des locuteurs, `blood` |
| `STT_THREADS` | dictee | Fils d'un même calcul au plus, 4 par défaut |
| `TASK_RETENTION_HOURS` | dictee | Durée de conservation du résultat d'une tâche, comptée depuis sa fin, 24 par défaut |
| `TTS_ENGINE` | dictee | Moteur de la synthèse vocale, `openai` |
| `TTS_MAX_CONCURRENT` | dictee | Synthèses confiées en même temps au serveur de voix, 1 par défaut |
| `TTS_SAMPLE_RATE` | dictee | Fréquence du PCM que rend le serveur de voix, 24000 par défaut |
| `TTS_URL` | dictee | Adresse du serveur de voix, `http://phonon:8880` par défaut |
| `VAD_MODEL_URL`, `VAD_MODEL_SHA256` | dictee-models | Adresse et empreinte du modèle de détection de voix |

Le service `conversation` lit en plus `DICTEE_API_KEY`, la clé avec laquelle il appelle dictee.

### 4.6 Domaine

Le domaine public pointe sur le service `dictee`, port 8000. Le proxy ne doit pas ajouter d'authentification basique, qui occupe l'en-tête `Authorization`, celui où les apps standard placent leur clé. dictee contrôle l'accès lui-même : par clé pour l'API, par le fournisseur d'identité pour la page.

### 4.7 Mémoire, disque et concurrence

Les modèles et les calculs de transcription vivent dans le processus de dictee : un excès de mémoire arrêterait tout. Deux limites fixes bornent les calculs : une seule réunion à la fois, et deux parties de 30 s au plus écrites par Cohere en même temps, réunions comprises. Une demande de plus attend son tour au lieu d'être refusée, et son annulation la retire de l'attente. Le tour se prend pour chaque partie, donc une dictée courte n'attend pas la fin d'une réunion. Le direct n'entre pas dans cette limite, car `LIVE_MAX_SESSIONS` le borne. Sur une machine de test à 4 cœurs, la mémoire vaut 597 Mo au démarrage, 828 Mo au plus après des essais courts et 821 Mo au plus pendant une réunion de 33 minutes. Le README donne les durées mesurées sur le serveur de production.

dictee passe ses tâches par une file à lui. Une tâche courte, dont l'audio dure `LONG_AUDIO_SECONDS` ou moins, part tout de suite. Les tâches longues passent une à la fois, dans l'ordre d'arrivée, et au plus `MAX_QUEUED_LONG` d'entre elles attendent (3 par défaut) : un envoi long de plus reçoit l'erreur 429 `long_audio_busy`.

Une tâche longue réserve sa place pendant le décodage, dès que l'audio dépasse `LONG_AUDIO_SECONDS` : le refus tombe donc avant que dictee ait décodé le reste du fichier. La place se rend à la fin de la tâche, quelle que soit la sortie. Un flux `stream=true` sur un audio long prend sa place de la même façon, sans être enregistré.

Le WAV décodé vit sur le disque, dans le dossier `tasks` à côté de la base (`/data/tasks/<id>/audio.wav`, sur le volume `dictee-data`). Un fichier entier passe en mémoire un morceau de 40 s au plus à la fois, alors qu'une réunion garde tout son son en échantillons le temps de sa transcription. Un WAV pèse 32 000 octets par seconde : une tâche de 2 heures, la durée maximale d'un audio, occupe 230 Mo, soit près de 1 Go pour la tâche longue qui tourne et les trois qui attendent. dictee efface l'audio d'une tâche à sa fin, qu'elle ait réussi, échoué ou été annulée.

## 5. API

### 5.1 Routes

| Route | Rôle |
|---|---|
| `POST /v1/audio/transcriptions` | Toutes les transcriptions de fichier, synchrones ou en arrière-plan |
| `GET /v1/audio/transcriptions/{id}` | État et résultat d'une tâche (section 5.6) |
| `POST /v1/audio/transcriptions/{id}/cancel` | Annulation d'une tâche (section 5.6) |
| `GET /v1/realtime?intent=transcription` (WebSocket) | Dictée en direct (section 5.7) |
| `POST /v1/audio/speech` | Synthèse vocale |
| `GET /v1/models` | Liste des modèles, pour les apps qui découvrent les modèles avant d'appeler |
| `GET /health` | Santé, pour le healthcheck du compose |
| `GET /` | Page de configuration |
| `GET /login`, `GET /auth/callback`, `POST /logout` | Connexion OIDC |
| `GET /icon.svg`, `GET /apple-touch-icon.png` | Icône de dictee (onglet, écran d'accueil, en-tête des pages), servie sans session |
| `GET /fonts/Figtree-Variable.ttf` | Police des pages (design system Stack UI), servie sans session |

Les routes des tâches et de la dictée en direct demandent la même clé que les autres routes `/v1` (section 5.4).

### 5.2 Transcription

La route suit `POST /v1/audio/transcriptions` d'OpenAI, en multipart. Le modèle demandé choisit le traitement.

| Modèle demandé | Traitement |
|---|---|
| `dictee` | Transcription brute |
| `dictee-diarize` | Transcription avec locuteurs |
| `gpt-4o-transcribe-diarize` | Transcription avec locuteurs |
| Tout autre nom (`whisper-1`, `gpt-4o-transcribe`…) | Transcription brute |

Le format `diarized_json` impose le traitement avec locuteurs, quel que soit le modèle.

Le traitement et les drapeaux `stream` et `background` choisissent le chemin de la transcription.

| Demande | Chemin | Tâche enregistrée |
|---|---|---|
| `dictee`, sans `stream` | Fichier entier par morceaux, un appel au moteur par morceau (section 6.1) | Oui |
| Traitement avec locuteurs, sans `stream` | Une seule réunion, que le moteur traite en entier (section 6.3) | Oui |
| Tout traitement avec `stream=true` | Transcription au fil de l'eau (section 6.4) | Non |
| `stream=true` et `background=true` | Aucun : refus 400, code `unsupported_combination` | Non |

Sans `background`, dictee décode l'envoi, crée la tâche ou rejoint une tâche identique (section 5.6), attend sa fin et répond dans le format demandé. Si le client raccroche, la tâche continue. Une tâche en échec donne l'erreur qu'aurait donnée une requête sans tâche (429, 502 ou 500), et une tâche annulée pendant l'attente donne 409 `task_cancelled`. Avec `background=true`, dictee répond tout de suite 200 avec l'objet tâche. Dans les deux cas, un audio illisible, de plus de 2 heures ou sans place dans la file des tâches longues est refusé avant toute tâche.

| Champ | Usage |
|---|---|
| `file` | L'audio, dans tout format que ffmpeg lit, de 2 heures au plus pour tous les modes |
| `model` | Le traitement, selon le tableau ci-dessus |
| `language` | Code ISO-639-1, transmis au moteur ; un code régional (`fr-FR`) est ramené à sa langue (`fr`). Absent ou `auto`, le modèle devine la langue et les réponses détaillées annoncent `und`. |
| `prompt` | Complète le glossaire de l'utilisateur, un terme par ligne comme sur la page et dans les mêmes bornes (500 lignes et 20 000 caractères). Ses termes s'ajoutent sans doublon à ceux du compte, et les phrases de contexte (plus de 5 mots ou un point final) sont écartées. dictee ne transmet jamais ce texte au moteur. |
| `response_format` | `json` (défaut), `text`, `srt`, `vtt`, `verbose_json`, `diarized_json` |
| `stream` | `true` envoie des événements SSE, sans tâche enregistrée |
| `background` | `true` lance la tâche en arrière-plan et rend tout de suite son objet ; `false` par défaut. Refusé avec `stream`. |
| `timestamp_granularities[]` | `word` et `segment`, pour `verbose_json` |
| `chunking_strategy`, `temperature`, `known_speaker_names[]`, `known_speaker_references[]` | Acceptés et ignorés |

Les instants des mots sont approchés : Cohere ne dit pas quand chaque mot est prononcé, et dictee répartit les mots d'une partie de 30 s au plus sur ses passages parlés, au prorata de leur nombre de caractères. Un texte sans espaces entre les mots, comme en japonais ou en chinois, forme un seul « mot » par partie et donne des sous-titres très longs.

Formes des réponses :

- `json` : `{"text": ...}`.
- `verbose_json` : `text`, `language`, `duration`, puis `words` ou `segments` selon `timestamp_granularities[]`.
- `diarized_json` : `text`, `duration` et `segments`. Chaque segment porte `id`, `start`, `end`, `speaker`, `text` et `type: "transcript.text.segment"`. Les locuteurs s'appellent A, B, C dans l'ordre de leur première prise de parole.
- `srt` et `vtt` : sous-titres horodatés. Avec locuteurs, chaque sous-titre VTT porte la balise de voix `<v A>`, et chaque sous-titre SRT commence par « A : ».
- `text` : le texte seul. Avec locuteurs, chaque tour de parole forme un paragraphe préfixé par son locuteur.

Événements de streaming : `transcript.text.delta` au fil de la transcription, `transcript.text.segment` pour chaque segment avec locuteur, puis `transcript.text.done` avec le texte complet.

### 5.3 Synthèse vocale

La route suit `POST /v1/audio/speech` d'OpenAI.

| Champ | Usage |
|---|---|
| `input` | Le texte à dire |
| `voice` | Une voix du serveur de voix (phonon-40m-fr en propose 16, dont `Lucien`), sans distinction de casse. Tout autre nom, dont les voix OpenAI (alloy, nova…), prend la voix de l'utilisateur. La voix de l'utilisateur et `DEFAULT_VOICE` se comparent de même à la liste du moteur, sans distinction de casse, et partent écrites comme le moteur les écrit. Si le moteur ne propose pas la voix de l'utilisateur (une voix d'un ancien moteur, par exemple), `DEFAULT_VOICE` la remplace et le journal garde un avertissement avec son nom. |
| `model` | Accepté et sans effet sur la synthèse, car le serveur de voix ne choisit pas son modèle d'après ce champ ; il figure dans la ligne de journal |
| `response_format` | `mp3` (défaut, comme chez OpenAI), `opus`, `aac`, `flac`, `wav`, `pcm` |
| `speed` | De 0,25 à 4, appliquée par ffmpeg |
| `instructions`, `stream_format` | Acceptés et ignorés : la réponse est toujours un flux audio |

La langue de synthèse est le français. dictee envoie le son phrase par phrase (section 6.5).

### 5.4 Accès

Chaque appel porte une clé dans `Authorization: Bearer`.

| Clé | Utilisateur retenu |
|---|---|
| Clé personnelle | Son propriétaire |
| Clé de service d'Open WebUI | Le compte dont l'email du fournisseur d'identité égale `X-OpenWebUI-User-Email`. Les valeurs par défaut s'appliquent si l'en-tête manque ou si l'email est inconnu. |
| Clé absente, inconnue ou révoquée | Refus 401 |

dictee ne lit `X-OpenWebUI-User-Email` qu'avec la clé de service d'Open WebUI. Avec une clé personnelle, il l'ignore.

Les clés personnelles commencent par `dk_`. Elles sont stockées hachées en SHA-256 et ne s'affichent qu'à leur création. La page montre leur préfixe pour les reconnaître.

### 5.5 Erreurs

Les erreurs suivent l'enveloppe d'OpenAI, `{"error": {"message", "type", "param", "code"}}`. dictee répond :

- 400 pour une requête invalide, dont un audio de plus de 2 heures (`audio_too_long`) et `stream` avec `background` (`unsupported_combination`) ;
- 401 pour une clé refusée ;
- 404 pour un identifiant de tâche inconnu, effacé ou d'un autre compte ;
- 409 (`task_cancelled`) à une requête synchrone dont la tâche a été annulée avant sa fin ;
- 413 au-delà de `MAX_UPLOAD_MB` ;
- 422 pour un audio illisible ;
- 429 quand le moteur est saturé (`overloaded`) ou quand la file des tâches longues est pleine (`long_audio_busy`) ;
- 500 pour une panne imprévue, ou pour une tâche abandonnée après trois démarrages sans avoir fini (`interrupted`) ;
- 502 quand le moteur ne répond pas (`upstream_error`).

### 5.6 Tâches

Une transcription de fichier sans `stream` crée une tâche, ou en rejoint une identique. L'identifiant d'une tâche est `trn_` suivi de 26 caractères, qui se trient dans l'ordre de création. `GET /v1/audio/transcriptions/{id}` rend l'objet de la tâche, et `POST /v1/audio/transcriptions/{id}/cancel` l'annule.

```json
{
  "id": "trn_01JD…",
  "object": "audio.transcription.task",
  "status": "in_progress",
  "model": "dictee-diarize",
  "created_at": 1793500000,
  "completed_at": null,
  "expires_at": null,
  "duration": 7180.4,
  "progress": 0.42,
  "error": null,
  "output": null
}
```

- `status` prend les valeurs du mode `background` d'OpenAI : `queued`, `in_progress`, `completed`, `failed`, `cancelled`.
- `created_at`, `completed_at` et `expires_at` sont des dates en secondes Unix. Les deux dernières valent `null` tant que la tâche n'est pas finie, qu'elle ait réussi, échoué ou été annulée.
- `duration` est la durée de l'audio, en secondes.
- `progress` va de 0 à 1 : c'est la part des morceaux traités pour un fichier entier. Pour une réunion, le moteur n'annonce pas d'avancement : dictee l'estime d'après le temps écoulé, à raison de dix secondes d'audio par seconde (vitesse mesurée sur le serveur), et l'arrête à 0,95 tant que la tâche n'est pas finie.
- `error` vaut `{"code", "message"}` pour une tâche en échec, et `null` sinon. Le code est `overloaded`, `upstream_error`, `interrupted`, ou `server_error` pour une panne imprévue (section 5.5).
- `output` est toujours présent et vaut `null` tant que la tâche n'a pas réussi. Une fois la tâche réussie, c'est un objet pour `json`, `verbose_json` et `diarized_json`, ou une chaîne pour `text`, `srt` et `vtt`. Le VTT d'une tâche avec locuteurs porte des balises de voix comme `<v A>`.

Le POST en arrière-plan rend `output` dans le format et les granularités de sa propre requête, même lorsqu'il rejoint une tâche déjà finie. Le GET accepte `response_format` et, pour `verbose_json`, `timestamp_granularities[]=word` et `timestamp_granularities[]=segment` répétés. Sans option, le GET garde le format et les granularités de création ; avec un format explicite et sans granularité, il prend `segment`. Des granularités inconnues ou demandées pour un autre format reçoivent une erreur 400. Les choix de rendu ne modifient pas la tâche et ne relancent pas la transcription.

Une lecture ne modifie pas le traitement effectué. Une tâche brute refuse `diarized_json`, et une tâche avec locuteurs accepte tous les formats. Une combinaison incompatible reçoit HTTP 400 `incompatible_response_format`.

L'annulation arrête la tâche partagée par tous les envois qui l'ont rejointe, efface son audio et rend l'objet au statut `cancelled`. Elle est idempotente et sans effet sur une tâche déjà finie, que l'objet rend telle qu'elle est. Le moteur s'arrête à la fin de la partie en cours et ne garde aucun résultat.

Une tâche n'est visible que de son propriétaire, le compte que désigne la clé (le compte par défaut pour la clé de service d'Open WebUI sans email connu). Pour tout autre appelant, l'identifiant répond 404, comme un identifiant inconnu ou effacé.

**Envoi identique.** Deux envois sont identiques quand ils ont le même propriétaire, les mêmes octets de fichier (empreinte SHA-256 calculée pendant la réception), la même langue, le même mode (brut ou avec locuteurs) et le même glossaire. C'est le mode qui compte et non le nom du modèle : deux noms de modèle qui donnent le même mode rejoignent la même tâche. Le format de réponse et les granularités ne comptent pas : le résultat est gardé sous une forme neutre et rendu à la demande. Un envoi identique à une tâche `queued` ou `in_progress` la rejoint. Identique à une tâche `completed` non effacée, il reçoit son résultat sans retraitement. Une tâche `failed` ou `cancelled` ne se rejoint pas : l'envoi crée une nouvelle tâche. La règle vaut avec ou sans `background`, de sorte qu'une application peut renvoyer sa demande sans créer de doublon.

**Conservation.** Une tâche finie, réussie ou non, reste lisible pendant `TASK_RETENTION_HOURS` heures (24 par défaut) après sa fin. Un ménage, toutes les 10 minutes, efface ensuite la tâche avec ses morceaux, ainsi que les dossiers de tâche sans ligne en base qui datent de plus d'une heure.

### 5.7 Dictée en direct

`GET /v1/realtime?intent=transcription` ouvre une connexion WebSocket qui suit le Realtime d'OpenAI en mode transcription : le client envoie l'audio au fil de la dictée, et dictee renvoie le texte. La connexion porte la clé de l'appelant dans `Authorization: Bearer`, avec les règles de la section 5.4. Une clé refusée, une URL sans `intent=transcription` ou un paramètre `model` qui n'est ni un modèle de dictee ni un modèle dont le nom contient `transcribe` ouvrent la connexion, envoient un événement `error` puis la ferment avec le code 1008. Une dictée en direct ne rend que le texte brut, sans personnes.

| Événement du client | Ce que fait dictee |
|---|---|
| Ouverture | Identifie l'appelant, charge son glossaire et envoie `session.created`. |
| `session.update`, `session.type` à `transcription` | Lit `audio.input.format` (`audio/pcm` seulement, PCM16 mono, `rate` de 8000 à 96000, 24000 par défaut), la langue (`transcription.languages[0]`, sinon `transcription.language` ; le français par défaut, et la session annonce alors une langue nulle), `transcription.keywords` (ajoutés au glossaire de l'appelant pour cette session), `transcription.prompt` (lu comme le glossaire de la page, un terme par ligne) et `turn_detection`. `delay`, `model` et `noise_reduction` sont acceptés et ignorés. Répond `session.updated` avec la session effective. Une fois l'audio commencé, les réglages ne changent plus (erreur `session_already_started`). |
| `turn_detection` absent ou `null` | Le client valide chaque prise de parole par `input_audio_buffer.commit`. |
| `turn_detection` de type `server_vad` ou `semantic_vad` | Refusé par une `error` de code `unsupported_turn_detection` : dictee ne ferme pas seul une prise de parole, c'est le client qui valide chacune, et il n'a pas de détection sémantique. |
| `input_audio_buffer.append` (PCM16 en base64) | Décode l'audio et le transmet au moteur de dictée en direct. |
| `input_audio_buffer.commit` | Envoie `input_audio_buffer.committed` avec l'`item_id` de la prise de parole et le `previous_item_id`, puis transmet le commit au moteur. Sans audio à valider, une `error` de code `input_audio_buffer_commit_empty` répond, et la session continue. |
| `input_audio_buffer.clear` | Transmet au moteur, qui écarte l'audio de la prise de parole en cours, puis envoie `input_audio_buffer.cleared`. |

Pendant la session, chaque texte partiel du moteur devient un `conversation.item.input_audio_transcription.delta` (`item_id`, `content_index` à 0, `delta`). Les textes finals d'une prise de parole, joints par une espace, forment un seul `conversation.item.input_audio_transcription.completed` (`item_id`, `content_index`, `transcript`, et `usage` avec la durée de l'audio de la prise de parole en secondes), que dictee envoie après `input_audio_buffer.committed`, quand le moteur a rendu tous les textes de la prise de parole. Avec le moteur intégré, TinyASR écoute le son ramené à 16 kHz par dictee. Un mot part en texte partiel quand il est devenu stable, une seule fois ; sa graphie et sa ponctuation peuvent encore changer dans le texte final, auquel dictee applique le glossaire. Un signe seul n'arrive que dans le texte final.

L'`item_id` d'une prise de parole (`item_` suivi d'un compteur) naît au premier `append` qui suit le commit précédent : les textes partiels portent donc déjà l'identifiant que `committed` annoncera. Une seule session du moteur sert toute la connexion, car le moteur accepte plusieurs commits dans une même session. dictee ouvre cette session au premier `append`, avec la langue, et la ferme quand le client part. Le premier modèle qui connaît la langue écoute : français et allemand, puis anglais, espagnol, italien et portugais. Une autre langue ferme la session sur une erreur du moteur. dictee accepte `LIVE_MAX_SESSIONS` sessions au plus (2 par défaut), et la connexion suivante reçoit l'erreur de saturation. Le moteur ne reçoit pas de glossaire : celui de l'appelant, les entrées du `prompt` et les `keywords` servent à la correction du texte final. Quand le calcul prend du retard, la session garde jusqu'à 120 s d'audio en attente, puis la connexion reçoit l'erreur de saturation.

Une session s'arrête après 2 heures d'audio reçu (erreur `audio_too_long`) ou 30 minutes sans événement du client (erreur `idle_timeout`), avec le code de fermeture 1000. Une panne du moteur envoie une `error` et ferme avec le code 1011. Les erreurs partent en événements `error` au format OpenAI (`type`, `code`, `message`, `param`, `event_id`), avec des messages fixes. La dictée en direct n'est pas enregistrée et ne passe pas par la file des tâches longues.

## 6. Traitement interne

### 6.1 Tronc commun de la transcription

1. dictee identifie l'appelant et charge ses réglages.
2. Il reçoit l'envoi dans un fichier temporaire, en calculant l'empreinte SHA-256 du fichier pendant la réception, puis cherche une tâche identique (section 5.6). S'il en trouve une, il la rejoint sans rien décoder.
3. Sinon, ffmpeg convertit l'audio en WAV PCM16 mono 16 kHz, écrit sur le disque dans le dossier d'une tâche neuve (section 4.7). Un audio illisible, de plus de 2 heures ou sans place dans la file des tâches longues est refusé à ce moment, sans créer de tâche. Le fichier temporaire de l'envoi disparaît dès la fin du décodage.
4. dictee enregistre la tâche avec ses réglages figés (langue, traitement et glossaire), qu'une reprise réutilise tels quels. Il la confie à la file, puis la requête attend sa fin, ou répond tout de suite avec `background=true` (section 5.2).
5. Le traitement suit le mode de la tâche : un fichier entier par morceaux (`dictee`, ci-dessous), ou une réunion avec les personnes (section 6.3).
6. À la fin de la tâche, réussie ou non, dictee efface son audio. Le résultat reste en base pendant `TASK_RETENTION_HOURS` heures (section 5.6).

**Morceaux.** Un fichier entier passe par le moteur un morceau à la fois : la mémoire reste bornée, et chaque morceau fini est gardé en base. Un audio de 40 s ou moins forme un seul morceau. Pour un audio plus long, une passe de ffmpeg avec le filtre `silencedetect` (seuil de -35 dB, silence d'au moins 0,3 s) repère les silences. Chaque morceau vise 30 s : sa fin est le milieu du silence le plus proche de 30 s après son début, parmi ceux qui tombent entre 20 et 40 s, et à défaut une coupe nette à 30 s. Les points de coupe sont enregistrés avec la tâche, pour qu'une reprise retrouve les mêmes morceaux. Pour chaque morceau, le moteur cherche les passages parlés avec silero, coupe aux pauses et fait écrire chaque partie par Cohere. Un morceau sans voix rend un texte vide sans appeler Cohere, qui inventerait des mots dans le bruit. Les mots de chaque morceau sont décalés du début du morceau, et le texte et les mots, une fois corrigés par le glossaire, sont écrits en base dès la réponse du moteur. Le texte final joint les textes non vides des morceaux par une espace, et `progress` vaut la part des morceaux faits.

**Glossaire.** Le moteur ne reçoit pas le glossaire de l'appelant. Après la transcription, dictee remplace dans le texte et dans les mots chaque variante entendue d'un terme (`Terme (souvent entendu : a, b)`) par ce terme, par mot entier et sans tenir compte de la casse. La correction s'applique aux morceaux, aux réunions, au texte progressif et aux textes finals de la dictée en direct. Un terme sans variante entendue n'a pas d'effet.

**Reprise.** Au démarrage, dictee remet en file les tâches `queued` et `in_progress`, de la plus ancienne à la plus récente. Une tâche en fichier entier reprend au premier morceau non terminé, sans renvoyer les autres au moteur. Une réunion repart du début, car sa transcription ne se reprend pas à mi-chemin. La base compte les démarrages d'une tâche : une tâche `in_progress` trouvée au démarrage après trois démarrages passe en `failed`, avec le code `interrupted`.

**Pannes du moteur.** Les modèles sont chargés avant l'écoute, donc le moteur intégré se dit toujours prêt. Le lanceur de tâches garde ses reprises pour un moteur injoignable ou saturé : il attend qu'il se dise prêt, puis réessaie après une pause de 2, 5 puis 10 s, trois fois au plus. Un audio que le moteur ne peut pas lire fait passer la tâche en `failed` avec le code `upstream_error`.

### 6.2 Retrait de la reformulation

La reformulation par LLM et le modèle `dictee-clean` ont été retirés. Une requête qui envoie encore ce nom reçoit le texte brut, comme pour tout nom inconnu, et dictee n'appelle plus de passerelle.

### 6.3 `dictee-diarize`

Nemotron écoute d'abord tout le fichier par tranches de 30 s et en tire les tours de parole. Cohere écrit ensuite chaque tour comme un morceau, et chaque mot porte la personne de son tour. Le début et la fin d'un tour viennent de Nemotron, et les instants des mots ne les dépassent pas. Une seule réunion se transcrit à la fois. Pendant ce temps, dictee estime l'avancement d'après le temps écoulé (dix secondes d'audio par seconde, plafonné à 95 % du fichier), et `progress` s'écrit en base au plus toutes les 5 s. Un audio sans mot reconnu rend un texte vide.

dictee renomme les personnes A, B, C dans l'ordre de leur première apparition parmi les mots, et rattache un mot sans personne à la personne du mot qui le précède. Les mots consécutifs d'une même personne forment un segment, et chaque changement de personne ouvre un nouveau segment.

### 6.4 Streaming

Avec `stream=true`, aucune tâche n'est créée : dictee décode l'audio dans un fichier temporaire, qu'il efface à la fin du flux. Le moteur ne rend aucun texte partiel : dictee coupe donc le fichier aux silences en morceaux de 15 s au plus et envoie un `transcript.text.delta` par morceau fini, et la concaténation des deltas égale le texte de `transcript.text.done`. Les routes savent aussi relayer le texte partiel d'un moteur qui en rendrait : un delta par morceau de texte, puis le reste du texte final, et rien de plus quand le texte final ne prolonge pas les morceaux déjà envoyés, le texte de `transcript.text.done` faisant alors foi. En mode locuteurs, le fichier se traite en une fois (section 6.3) : le texte arrive en une fois, et les segments partent à la fin, avant `transcript.text.done`. Un audio long prend sa place dans la file des tâches longues (section 4.7). Une coupure du client arrête le traitement, qui n'est ni repris ni enregistré.

### 6.5 Synthèse vocale

1. dictee charge la voix de l'utilisateur.
2. Il découpe le texte en phrases sur la ponctuation finale et les sauts de ligne. Une phrase de plus de 300 caractères est recoupée sur ses virgules.
3. Il envoie chaque phrase au serveur de voix (`POST /v1/audio/speech` avec `response_format=pcm`), l'une après l'autre, et reçoit du PCM à la fréquence du moteur (`TTS_SAMPLE_RATE`, 24 kHz pour phonon). Il ne confie au serveur que `TTS_MAX_CONCURRENT` synthèses à la fois (une par défaut) et met les autres en attente.
4. Un seul processus ffmpeg par réponse reçoit l'audio des phrases à la suite, applique la vitesse et encode dans le format demandé. dictee transmet sa sortie au client au fil de l'eau : le son de la première phrase part sans attendre les suivantes.

### 6.6 Journaux

dictee écrit une ligne par requête. Elle donne l'identifiant de l'utilisateur (`default` pour le compte par défaut), la route, le modèle, le traitement (`mode`), la durée de l'audio, le temps du moteur, le nombre de passages d'une réponse en continu dont le texte final ne prolonge pas les morceaux déjà envoyés (un nombre, sans le texte), le code de réponse et, en dernier, l'identifiant de la tâche (`task`) que la requête a créée ou rejointe. Pour une requête qui passe par une tâche, `engine_ms` reste à `-` : les temps de la tâche sont sur sa propre ligne.

Chaque tâche écrit une ligne à sa fin, quelle que soit cette fin (réussie, en échec ou annulée), en plus de la ligne de la requête qui l'a créée. Cette ligne donne `task` (l'identifiant), `user`, `mode`, `audio_s` (la durée de l'audio), `chunks` (le nombre de morceaux, `-` pour une réunion), `starts` (le nombre de démarrages), `retries` (le nombre de reprises auprès du moteur), `engine_ms` (le temps passé dans les appels de transcription au moteur, pauses et attentes de sa disponibilité exclues), `status` et `error` (le code d'échec, `-` sinon).

Une session de dictée en direct écrit une ligne à sa fermeture : `user`, `route=realtime`, `audio_s` (l'audio reçu, en secondes), `turns` (le nombre de prises de parole validées) et `status`, qui dit comment la connexion s'est terminée : `closed` quand le client part, `idle`, `limit`, ou le code de l'erreur qui l'a fermée.

Les journaux ne contiennent jamais le texte, l'audio ni le glossaire, et d'une exception imprévue seul le nom de la classe est journalisé. dictee garde l'audio d'une tâche jusqu'à sa fin et son texte 24 heures après (section 7.3).

La ligne de la synthèse donne `user`, `route=speech`, `model` (celui de la requête, rendu sûr pour une ligne de journal), `chars`, `sentences`, `voice`, `format`, `first_ms`, `engine_ms` et `status`. `first_ms` est le délai entre l'arrivée de la requête et le premier PCM du moteur : il compte la lecture des voix (à la première requête du processus), le profil et la synthèse de la première phrase. `engine_ms` est le temps cumulé des appels au moteur pour cette requête, lecture des voix et synthèse de chaque phrase, y compris un appel qui échoue ou qu'un client qui raccroche fait abandonner. Un champ inconnu s'écrit `-` : `first_ms` quand le moteur n'a rendu aucun PCM, `engine_ms` quand aucun appel n'a eu lieu.

## 7. Espace utilisateur et page de configuration

### 7.1 Connexion

La page se connecte au fournisseur d'identité en OpenID Connect (code d'autorisation avec PKCE, portées `openid email profile`). Tout compte du fournisseur peut se connecter. Le compte dictee se crée à la première connexion et se rattache au `sub` du fournisseur. L'email est mis à jour à chaque connexion, car c'est lui qui relie un appel d'Open WebUI à son compte. La session tient dans un cookie signé par `SESSION_SECRET`, avec les attributs `Secure`, `HttpOnly` et `SameSite=Lax`. Elle garde le numéro du compte et son `sub`, et chaque requête compare ce `sub` à celui du compte : une session dont le compte a disparu, ou dont le numéro a été repris par un autre `sub` après une remise à zéro de la base, est vidée comme une session absente.

Le client OIDC se crée chez le fournisseur d'identité avec l'adresse de retour `https://dictee.example.com/auth/callback`.

### 7.2 Page

La page est unique, rendue par le serveur sans framework JavaScript, et compte trois blocs. Chaque formulaire porte un jeton anti-CSRF.

| Bloc | Fonctionnement | Valeur par défaut |
|---|---|---|
| Clés | Créer une clé nommée (« Android », « Dictate »), affichée une seule fois. Révoquer une clé. Voir la date de dernière utilisation. | Aucune clé |
| Glossaire | Un terme par ligne, suivi si besoin de ses déformations connues : `Sortformer (souvent entendu : sort former, sortie former)`. La forme anglaise de l'ancien glossaire, `(often heard as: …)`, est aussi lue. | Vide |
| Voix | Choix parmi les voix du serveur de voix, avec un bouton qui fait entendre une phrase d'exemple. | `DEFAULT_VOICE` |

La page n'a pas de section d'administration. La clé de service d'Open WebUI et les réglages des moteurs restent dans le `.env`.

### 7.3 Base de données

La base SQLite vit dans le volume `dictee-data` et compte six tables.

| Table | Colonnes |
|---|---|
| `users` | `id`, `sub` (unique), `email` (unique), `name`, `created_at`, `last_login_at` |
| `api_keys` | `id`, `user_id`, `label`, `prefix`, `hash` (unique), `created_at`, `last_used_at`, `revoked_at` |
| `settings` | `user_id`, `glossary`, `instructions` (vidée et plus lue, gardée pour que la version précédente ouvre encore la base), `voice` (vide pour `DEFAULT_VOICE`) |
| `closed_sessions` | Empreintes des sessions déconnectées, jusqu'à leur échéance |
| `tasks` | `id` (texte `trn_…`), `owner` (numéro du compte, `NULL` pour le compte par défaut), `model`, `mode`, `language` (code ISO-639-1 ou `auto` ; une tâche créée avant la sortie de NeMo garde un code régional comme `fr-FR`), `response_format`, `granularities` (JSON), `upload_sha256`, `params_sha256` (langue, mode et glossaire), `params` (glossaire avec ses déformations, figé à la création, JSON), `status`, `error_code`, `error_message`, `duration`, `progress`, `cuts` (points de coupe, JSON, `NULL` tant qu'ils ne sont pas posés), `result` (forme neutre du résultat, JSON), `attempts` (démarrages), `created_at`, `started_at`, `completed_at`, `expires_at` |
| `task_chunks` | `task_id`, `idx`, `start`, `end`, `text`, `words` (JSON) ; clé (`task_id`, `idx`), effacés avec leur tâche |

Les dates des tâches sont des secondes Unix entières. Un index sur (`owner`, `upload_sha256`, `params_sha256`) sert la recherche d'un envoi identique (section 5.6). La forme neutre du résultat porte le texte, les mots, les segments d'une réunion, la durée et la langue : le format de réponse se choisit à la lecture.

Le schéma porte sa version dans `pragma user_version` (3 aujourd'hui) : une base neuve ou plus ancienne passe à 3 à l'ouverture, et une version plus récente reste telle quelle. À chaque démarrage, les tâches `clean` encore gardées deviennent des tâches `raw`, qui rendent leur texte brut, et la colonne `instructions` est vidée, même si la version précédente a écrit de nouvelles lignes après un retour arrière.

Une valeur vide dans `settings` renvoie au défaut au lieu de le recopier.

**Conservation.** Le texte et les mots d'une tâche restent en base jusqu'à `expires_at`, 24 heures après sa fin (`TASK_RETENTION_HOURS`), puis le ménage les efface. Son audio, sur le volume, disparaît dès sa fin. Le texte progressif et la dictée en direct n'écrivent rien en base.

### 7.4 Valeurs par défaut

La voix par défaut est `Lucien`, que le déploiement peut changer par `DEFAULT_VOICE`. Le glossaire par défaut est vide.

## 8. Tests

**Tests automatiques.** `blood test` couvre ce que dictee décide lui-même, avec de faux moteurs (un faux moteur de fichiers, une fausse oreille pour le direct, un faux rédacteur à la place de Cohere et un faux serveur de voix), sans réseau ni vrai modèle :

- l'identification par clé personnelle, l'en-tête d'Open WebUI accepté seulement avec la clé de service, et le refus d'une clé révoquée ;
- le choix du traitement selon le modèle et le format, et le refus de `stream` avec `background` ;
- les points de coupe (silence le plus proche de 30 s, coupe nette sans silence, morceaux qui couvrent tout l'audio sans trou ni chevauchement) et l'assemblage des morceaux ;
- les tâches : réponse identique pour chaque format, tâche qui continue quand le client raccroche, objet tâche en arrière-plan, annulation idempotente, 404 pour un autre propriétaire, envoi identique qui rejoint une tâche ;
- la reprise au redémarrage, les pannes du moteur, la file et le ménage ;
- le moteur intégré : refus d'un modèle absent ou d'une autre famille, répartition des mots sur la voix, réunion avec ses personnes, limites de calculs simultanés et annulation ;
- le renommage des personnes en A, B, C, et le découpage en segments ;
- chaque format de réponse, sous-titres avec locuteurs compris ;
- le découpage du texte en phrases et le choix de la voix ;
- le rééchantillonnage et la dictée en direct : chaque mot envoyé une fois, `Commit`, `Clear`, la saturation, et la traduction des événements du Realtime ;
- `prompt`, jamais transmis au moteur, et la correction du glossaire.

Les tests marqués `models` se jouent avec les vrais modèles, que `DICTEE_TEST_MODELS` désigne. La construction de l'image de dictee rejoue les tests rapides, et un test en échec l'arrête.

**Test d'intégration.** `blood run tools.main -- integration` lance le compose de test (`compose.integration.yaml`) en local avec les vrais modèles et de courts extraits audio sans contenu personnel. Il se joue à la demande, pas dans la CI, parce qu'il télécharge les vrais modèles et demande un jeton Hugging Face.

## 13. Hors périmètre

- Le mode temps réel d'Open WebUI, désactivé, et la conversation vocale de NeMo-Speech.cpp, réservée à CUDA.
- Le mode conversation du Realtime d'OpenAI et WebRTC : `/v1/realtime` ne sert que la transcription, par WebSocket.
- La reprise d'une réunion à mi-chemin après un redémarrage de dictee, et celle d'un texte progressif (`stream=true`) ou d'une dictée en direct après une coupure.
- La reconnaissance de locuteurs connus (`known_speaker_names[]`).
- L'app Android, dans son propre dépôt `supergeoff/dictee-app`.
- La sauvegarde du volume `dictee-data`, qui revient à la plateforme de déploiement.
