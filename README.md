# dictee-server

dictee est un point d'entrée audio auto-hébergé. Il sert la transcription, la séparation des locuteurs et la synthèse vocale, exécutées sur CPU, derrière une API compatible avec l'API audio d'OpenAI. dictee transcrit lui-même, dans son propre processus, avec la bibliothèque `ears` de [blood-stt](https://github.com/forktheseguys/blood-stt) (voir « Les moteurs »), et confie la synthèse de la voix à phonon-40m-fr.

Chaque utilisateur se connecte avec un fournisseur OIDC sur une petite page de configuration, où il gère ses clés, son glossaire et sa voix.

La spec est dans [`docs/superpowers/specs/2026-10-31-dictee-server-design.md`](docs/superpowers/specs/2026-10-31-dictee-server-design.md), mise à jour pour décrire les tâches, le découpage en morceaux, la dictée en direct et les moteurs par rôle. Le moteur intégré a sa propre spec, [`docs/superpowers/specs/2027-01-01-moteur-blood-design.md`](docs/superpowers/specs/2027-01-01-moteur-blood-design.md), et l'histoire du passage aux moteurs par rôle est dans [`docs/superpowers/specs/2026-11-28-moteurs-audio-design.md`](docs/superpowers/specs/2026-11-28-moteurs-audio-design.md). Les règles du dépôt pour les agents sont dans [`AGENTS.md`](AGENTS.md).

Les écrans de la page de configuration sont dessinés dans [`design/dictee-server.bleed`](design/dictee-server.bleed), qui s'ouvre avec [Bleed](https://github.com/anomalyco/bleed). Le code fait foi, et un changement d'écran se reporte dans ce fichier. La feuille de style et la police viennent de [Stack UI](https://github.com/supergeoff/stack-ui), version épinglée dans `dictee/package.blood`. Après un changement de version, `blood pkg update stack_ui_web` met à jour `package.lock`, à recopier dans `dictee/package.lock`.

## Mise en route

dictee est écrit en [Blood](https://github.com/anomalyco/blood) 0.0.28. Il faut Docker, Blood et ffmpeg. Le compose de production vit hors du dépôt, sur la plateforme de déploiement qui construit les images depuis `main` et garde le `.env`, et la spec le décrit (section 4). Le dépôt ne garde qu'un compose de test, `compose.integration.yaml`, que `blood run tools.main -- integration` lance en local.

Le `.env` et ses variables sont décrits dans la section suivante.

| Commande | Effet |
|---|---|
| `blood check && blood lint && blood test` | Contrôle le code et lance les tests, avec de faux moteurs et sans réseau. |
| `blood build <paquet> --dev -o bin/<nom>` | Construit un programme : `dictee`, `tools` et, pour le relais, `gate.main` (`bin/gate`). |
| `blood run tools.main -- integration` | Construit et lance la stack complète avec les vrais modèles (le premier lancement les télécharge), attend `/health`, puis joue les contrôles. Elle demande deux variables, `PTTS_MODEL` (`hf://gradium/phonon-40m-fr@<commit>`) et `HF_TOKEN`, que la commande lit pour fabriquer le `.env` (`PTTS_MODEL=<modèle> HF_TOKEN=<jeton> blood run tools.main -- integration`). Un `.env` déjà présent est gardé, mais la commande s'arrête s'il donne à un modèle une autre valeur que le compose. Elle laisse la stack démarrée et ne tourne pas dans la CI. |
| `blood run tools.main -- down` | Arrête la stack ; les volumes restent. |

La version Python reste au tag `pre-blood`.

## Les moteurs

Trois rôles audio passent chacun par un moteur, que trois variables du `.env` nomment. Une valeur absente ou vide vaut le moteur du tableau. Chaque rôle n'a aujourd'hui qu'un moteur : un autre nom arrête dictee au démarrage, avec le nom de la variable. Un ancien `.env` qui porte `STT_ENGINE=crispasr` ou `LIVE_ENGINE=crispasr-stream` empêche donc le démarrage. La couche qui sépare les routes des moteurs permet d'en brancher d'autres sans toucher aux routes.

**Mise à niveau.** Un ancien `.env` porte des variables `ASR_MODEL_URL`, `ASR_MODEL_SHA256`, `DIAR_MODEL_URL`, `DIAR_MODEL_SHA256`, `VAD_MODEL_URL` et `VAD_MODEL_SHA256` qui désignent les modèles de l'ancien moteur. Si le compose du déploiement reprend ces noms pour `dictee-models`, les anciens fichiers sont téléchargés et dictee refuse de démarrer. Avant de déployer :

1. retirez ou remplacez ces six variables, ou écrivez les valeurs en toutes lettres dans le compose ;
2. retirez `STT_ENGINE` et `LIVE_ENGINE` ;
3. déployez dictee, avec `DICTEE_API_KEY` renseignée pour s2s, avant le nouveau `s2s/conversation.yaml`.

| Variable | Rôle | Valeur | Moteur |
|---|---|---|---|
| `STT_ENGINE` | Transcription de fichier et locuteurs | `blood` | Dans le processus de dictee : Cohere Transcribe 2 Nano écrit le texte, Nemotron 3 Diarization sépare les locuteurs et silero repère la voix |
| `LIVE_ENGINE` | Dictée en direct | `blood` | TinyASR, dans le processus de dictee |
| `TTS_ENGINE` | Synthèse vocale | `openai` | Un serveur compatible avec `POST /v1/audio/speech`, ici ptts avec phonon-40m-fr |

### Réglages

dictee lit les variables suivantes. Seules les six marquées obligatoires doivent être données.

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `OPENWEBUI_SERVICE_KEY` | Clé de service d'Open WebUI | Aucune, obligatoire |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET` | Fournisseur d'identité de la page | Aucune, obligatoires |
| `PUBLIC_URL` | Adresse publique de dictee | Aucune, obligatoire |
| `SESSION_SECRET` | Signature du cookie de session | Aucune, obligatoire |
| `DB_PATH` | Base SQLite, à côté de laquelle vivent les tâches | `/data/dictee.db` |
| `DEFAULT_VOICE` | Voix par défaut | `Lucien` |
| `STT_ENGINE`, `LIVE_ENGINE`, `TTS_ENGINE` | Moteurs, voir ci-dessus | `blood`, `blood`, `openai` |
| `MODEL_DIR` | Dossier des modèles | `/models/current` |
| `STT_THREADS` | Fils d'un même calcul de transcription au plus, 1 au moins | 4 |
| `LIVE_MAX_SESSIONS` | Sessions de dictée en direct ouvertes en même temps | 2 |
| `LONG_AUDIO_SECONDS` | Seuil d'un audio long | 600 |
| `MAX_QUEUED_LONG` | Tâches longues en attente | 3 |
| `MAX_UPLOAD_MB` | Taille d'un envoi en Mo | 300 |
| `TASK_RETENTION_HOURS` | Conservation d'un résultat | 24 |
| `TTS_URL` | Adresse du serveur de voix | `http://phonon:8880` |
| `TTS_SAMPLE_RATE` | Fréquence du PCM du serveur de voix | 24000 |
| `TTS_MAX_CONCURRENT` | Synthèses confiées en même temps au serveur de voix | 1 |

Le serveur de voix reçoit `PTTS_MODEL`, `PTTS_LANG`, `PTTS_QUANT` et `HF_TOKEN`. Le téléchargement de phonon-40m-fr demande ce jeton, car son dépôt Hugging Face exige d'accepter ses conditions d'accès.

Le mode appel (`s2s`) a besoin de la variable `DICTEE_API_KEY`, qui porte la valeur de `OPENWEBUI_SERVICE_KEY` ou une clé personnelle (voir [`s2s/README.md`](s2s/README.md)).

### Modèles

Avant le démarrage de dictee, le service `dictee-models` lance `dictee pull-models`. Cette commande télécharge cinq fichiers dans `MODEL_DIR`, vérifie l'empreinte SHA-256 de chacun et ne retélécharge pas un fichier conforme. dictee les ouvre avant d'écouter : un fichier absent ou refusé arrête le démarrage avec `startup error: <fichier> : <raison>`. Le client HTTP de `pull-models` ne suit pas `HTTPS_PROXY`.

| Fichier | Modèle | Variables |
|---|---|---|
| `asr.gguf` | Cohere Transcribe 2 Nano (Q4_K_M) | `ASR_MODEL_URL`, `ASR_MODEL_SHA256` |
| `diar.gguf` | Nemotron 3 Diarization (q8_0) | `DIAR_MODEL_URL`, `DIAR_MODEL_SHA256` |
| `vad.onnx.gz` | silero | `VAD_MODEL_URL`, `VAD_MODEL_SHA256` |
| `live-fr.tzf.gz` | TinyASR, français et allemand | `LIVE_FR_MODEL_URL`, `LIVE_FR_MODEL_SHA256` |
| `live-en.tzf.gz` | TinyASR, anglais, espagnol, italien et portugais | `LIVE_EN_MODEL_URL`, `LIVE_EN_MODEL_SHA256` |

Le compose donne une valeur par défaut à ces dix variables, avec une adresse qui porte une révision. Le `.env` peut les remplacer par un modèle de la même famille.

L'image de dictee se compile pour AVX2 par défaut. L'argument de construction `BLOOD_CPU=x86-64-v4` vise un serveur qui a AVX-512.

### Mémoire et durées

Sur le serveur de production (6 cœurs AMD EPYC-Milan, sans AVX-512), un essai isolé du 2 janvier 2027 donne, sur des phrases françaises mises bout à bout :

| Mesure | `STT_THREADS=4` | `STT_THREADS=6` |
|---|---|---|
| Dictée de 14 s | 1,0 s | 0,8 s |
| Réunion de 15 min avec locuteurs | 113 s | 85 s |

Les mesures suivantes viennent d'une machine de test à 4 cœurs. Les durées des fichiers sont celles d'une compilation AVX2 avec `STT_THREADS=4`, où une réunion utilise 2 fils.

| Mesure | Résultat |
|---|---|
| Dictée de 14 s, machine au repos | Environ 1,6 s |
| Même dictée pendant une réunion | 2,6 à 2,7 s |
| Réunion de 2 min 26 avec locuteurs | 32 à 36 s, et 23 s avec `STT_THREADS=8` |
| Réunion de 33 min avec locuteurs | 467 s |
| Mémoire de dictee au démarrage, puis au plus après les essais courts | 597 Mo, puis 828 Mo |
| Mémoire du programme de test pendant la réunion de 33 min | 821 Mo au plus |
| Texte final d'une dictée en direct après la validation, deux sessions | Moins d'une seconde |

La même réunion de 2 min 26 a pris 10,9 s avec AVX-512 et 4 fils, contre 23 s avec AVX2. La plus longue réunion admise (2 heures) n'a pas été mesurée dans ces conditions. Le compose de test donne 3 Go au conteneur de dictee.

Une seule réunion se transcrit à la fois, et Cohere écrit deux parties de 30 s au plus en même temps, réunions comprises. Une demande de plus attend son tour, et une dictée courte passe entre deux parties d'une réunion.

Le dossier `crispasr/` reste dans le dépôt comme solution de repli, que dictee n'utilise pas. En local, l'essai d'intégration fabrique un `.env` d'essai s'il manque, et git l'ignore.

## Utiliser l'API

Chaque appel porte une clé dans l'en-tête `Authorization: Bearer <clé>`. Une clé personnelle, qui commence par `dk_`, se crée sur la page de configuration et ne s'affiche qu'une fois. Les exemples ci-dessous écrivent `<adresse>` pour l'adresse de dictee.

### Transcrire un fichier

`POST /v1/audio/transcriptions` suit la route d'OpenAI. Le client envoie le fichier audio dans un formulaire multipart (un formulaire qui transporte des fichiers) et reçoit le texte. Le champ `model` choisit le traitement.

| `model` | Résultat |
|---|---|
| `dictee` | Le texte brut. Tout autre nom de modèle, comme `whisper-1`, donne aussi le texte brut, sauf `gpt-4o-transcribe-diarize`, le nom du modèle d'OpenAI qui sépare les locuteurs : dictee le traite comme `dictee-diarize`. |
| `dictee-diarize` | Le texte avec ses locuteurs, nommés A, B, C dans l'ordre de leur première prise de parole. Le format `diarized_json` donne les mêmes locuteurs, quel que soit le modèle. |

Le champ `response_format` vaut `json` par défaut, et accepte `text`, `srt`, `vtt`, `verbose_json` et `diarized_json`. Le champ `language` est facultatif. Une langue envoyée (`fr`, `en`) est respectée, et les réponses détaillées (`verbose_json`) l'annoncent. Sans langue, ou avec `auto`, le modèle devine la langue sans la dire, et ces réponses annoncent `und`.

Le champ `prompt` complète le glossaire de l'utilisateur, un terme par ligne comme sur la page, dans les mêmes bornes (500 lignes et 20 000 caractères). Ses termes s'ajoutent sans doublon à ceux du compte et servent à la correction du glossaire. dictee ne transmet jamais le texte brut au moteur et écarte les phrases de contexte (plus de 5 mots ou un point final), qui ne sont pas des termes de glossaire. En direct, `transcription.prompt` suit la même règle.

dictee porte le glossaire lui-même. Après la transcription, il remplace dans le texte rendu chaque variante entendue d'un terme (`Terme (souvent entendu : a, b)`) par ce terme, par mot entier et sans tenir compte de la casse. Cette correction s'applique aux fichiers, aux tâches enregistrées et aux textes finals de la dictée en direct, et le moteur ne reçoit jamais les termes. Un terme sans variante entendue n'a pas d'effet.

```bash
curl https://<adresse>/v1/audio/transcriptions \
  -H "Authorization: Bearer dk_…" \
  -F file=@enregistrement.m4a \
  -F model=dictee
```

dictee découpe le fichier en morceaux d'environ 30 s, coupés dans les silences, que le moteur transcrit l'un après l'autre. Un morceau sans voix rend un texte vide. Pour une réunion avec locuteurs, le moteur écoute d'abord tout le fichier pour trouver les tours de parole, puis écrit chaque tour.

Les instants des mots sont **approchés**. Cohere ne dit pas quand chaque mot est prononcé : dictee répartit les mots d'une partie de 30 s au plus sur ses passages parlés, au prorata de leur nombre de caractères. Les granularités `word`, le SRT et le VTT en héritent. Un texte sans espaces entre les mots, comme en japonais ou en chinois, forme un seul « mot » par partie et donne des sous-titres très longs.

Chaque transcription de fichier est enregistrée comme une tâche dans la base de dictee. La requête attend la fin de la tâche. Si le client raccroche avant, la tâche continue, et le même fichier envoyé de nouveau retrouve la tâche en cours ou son résultat, sans tout recommencer.

Avec `stream=true`, dictee envoie le texte au fur et à mesure, en événements SSE (le serveur envoie ses événements un par un sur la même réponse HTTP). Le moteur ne rend aucun texte partiel : dictee coupe le fichier aux silences en morceaux de 15 s au plus et rend un événement `transcript.text.delta` par morceau fini, et leur concaténation égale le texte de l'événement `transcript.text.done`. Avec locuteurs, le texte arrive en une fois à la fin, suivi de l'événement final. Ce mode n'est pas enregistré : une coupure l'arrête sans reprise, et il ne se combine pas avec `background`.

### Lancer une transcription en arrière-plan

Avec `background=true`, dictee répond tout de suite avec l'objet de la tâche, et le client revient chercher le résultat quand il veut. Un fichier illisible, de plus de 2 heures ou refusé par la file d'attente reçoit sa réponse d'erreur tout de suite, sans tâche.

```bash
# Lancer la tâche : la réponse porte son identifiant, `trn_…`.
curl https://<adresse>/v1/audio/transcriptions \
  -H "Authorization: Bearer dk_…" \
  -F file=@reunion.mp3 -F model=dictee-diarize -F response_format=vtt \
  -F background=true

# Lire son état et, une fois terminée, son résultat VTT, même si la tâche a d'abord été créée en JSON.
curl 'https://<adresse>/v1/audio/transcriptions/trn_…?response_format=vtt' -H "Authorization: Bearer dk_…"

# L'annuler.
curl -X POST https://<adresse>/v1/audio/transcriptions/trn_…/cancel -H "Authorization: Bearer dk_…"
```

L'objet de la tâche donne :

- `status`, qui vaut `queued` (en file), `in_progress` (en cours), `completed` (réussie), `failed` (en échec) ou `cancelled` (annulée) ;
- `progress`, de 0 à 1 : la part des morceaux traités, ou, pour une réunion, une estimation. Le moteur n'annonce pas d'avancement pour une réunion : dictee l'estime d'après le temps écoulé, à raison de dix secondes d'audio par seconde, la vitesse mesurée sur le serveur avec `STT_THREADS=6`, et l'arrête à 0,95 tant que la tâche n'est pas finie. La barre peut donc attendre longtemps à 0,95 ;
- `output`, une fois la tâche réussie : la réponse dans le format demandé par l'envoi ou le GET, un objet JSON pour `json`, `verbose_json` et `diarized_json`, un texte pour `text`, `srt` et `vtt` ; le VTT avec locuteurs porte des balises comme `<v A>` ;
- `error`, pour une tâche en échec : un `code` et un `message` ;
- `created_at`, `completed_at` et `expires_at`, des dates en secondes Unix, ainsi que `duration`, la durée de l'audio en secondes.

Le POST en arrière-plan rend `output` dans le format demandé par cet envoi, même s'il rejoint une tâche déjà terminée. Le GET accepte `response_format` pour choisir le format de sa réponse ; sans ce paramètre, il garde le format demandé à la création de la tâche. Le changement de format ne modifie pas la tâche et ne relance pas la transcription.

Une lecture ne refait pas le traitement : une tâche brute refuse `diarized_json`. Une tâche avec locuteurs accepte tous les formats. Une demande incompatible reçoit une erreur 400 `incompatible_response_format`. Pour `verbose_json`, le GET accepte `timestamp_granularities[]=word` et `timestamp_granularities[]=segment`, seuls ou ensemble. Sans granularité, un format explicitement demandé utilise `segment` ; sans aucune option, les granularités de création restent utilisées. Une granularité inconnue ou demandée pour un autre format est refusée.

L'annulation arrête la tâche partagée par tous les envois qui l'ont rejointe. Elle est sans effet sur une tâche déjà finie, et la répéter ne change rien. Le moteur s'arrête à la fin de la partie en cours et ne garde aucun résultat. Une tâche n'est visible que de son propriétaire : pour tout autre appelant, comme pour un identifiant inconnu ou effacé, la réponse est 404.

Une tâche survit à un redémarrage de dictee. Une tâche en morceaux reprend au premier morceau non terminé, et une réunion repart du début. Un fichier renvoyé identique (même compte, mêmes octets, même langue, même mode et même glossaire) rejoint la tâche en file ou en cours, et reçoit le résultat d'une tâche réussie sans retraitement. C'est le mode qui compte et non le nom du modèle : deux noms de modèle qui donnent le même mode rejoignent la même tâche. Une tâche en échec ou annulée ne se rejoint pas : l'envoi crée alors une nouvelle tâche.

dictee efface l'audio d'une tâche dès sa fin. Son texte reste lisible 24 heures après la fin, puis dictee efface la tâche.

### Dicter en direct

`GET /v1/realtime?intent=transcription` ouvre une connexion WebSocket (une connexion qui reste ouverte pour que le client et le serveur s'envoient des messages dans les deux sens). Elle suit le Realtime d'OpenAI en mode transcription, à une différence près : le client valide lui-même chaque prise de parole.

Le client ouvre la connexion avec sa clé, puis :

- règle la session par `session.update` : audio PCM16 (de l'audio brut sur 16 bits, en mono) à une fréquence de 8000 à 96000 Hz, 24000 par défaut, langue (le français par défaut, annoncé par une langue nulle dans la session) et `keywords`, des termes ajoutés au glossaire de son compte ;
- envoie l'audio encodé en base64 (une écriture du binaire en texte) par `input_audio_buffer.append` ;
- valide chaque prise de parole par `input_audio_buffer.commit`.

dictee renvoie le texte au fil de la parole dans des événements `conversation.item.input_audio_transcription.delta`, puis le texte final de chaque prise de parole dans un événement `conversation.item.input_audio_transcription.completed`.

TinyASR écoute dans le processus de dictee, qui ramène le son à 16 kHz. Le français est utilisé quand aucune langue n'est donnée, et dictee connaît le français et l'allemand, l'anglais, l'espagnol, l'italien et le portugais ; une autre langue ferme la session avec une erreur. Un mot part en texte partiel quand il est devenu stable, une seule fois ; sa graphie et sa ponctuation peuvent encore changer dans le texte final, qui arrive à la validation du client et auquel dictee applique le glossaire. dictee accepte `LIVE_MAX_SESSIONS` sessions à la fois (2 par défaut) : au-delà, la connexion reçoit l'erreur de saturation. Quand le calcul prend du retard, la session garde jusqu'à 120 s d'audio en attente, puis la connexion reçoit l'erreur de saturation. Sur la machine de test à 4 cœurs, le processus de test occupe 97 Mo avec les modèles du direct ouverts et 149 Mo avec deux sessions. Avec le client Python d'OpenAI, une session ressemble à ceci :

```python
from openai import OpenAI

client = OpenAI(api_key="dk_…", base_url="https://<adresse>/v1")
with client.realtime.connect(extra_query={"intent": "transcription"}) as connection:
    connection.send(
        {
            "type": "session.update",
            "session": {
                "type": "transcription",
                "audio": {"input": {"format": {"type": "audio/pcm", "rate": 24000}, "turn_detection": None}},
            },
        }
    )
    connection.input_audio_buffer.append(audio=audio_pcm_en_base64)
    connection.input_audio_buffer.commit()
    event = connection.recv()  # à répéter jusqu'à l'événement `…transcription.completed`
```

La dictée en direct ne rend que le texte brut, sans locuteurs. Elle refuse `turn_detection` de type `server_vad`, parce que dictee ne ferme pas seul une prise de parole : c'est le client qui valide chacune par un commit. Elle n'est pas enregistrée, et une coupure n'est pas reprise.

### Synthétiser une voix

`POST /v1/audio/speech` suit la route d'OpenAI et rend l'audio de la phrase envoyée. Les voix sont celles du serveur de voix : phonon-40m-fr en propose 16, dont `Lucien`, la voix par défaut du déploiement visé. Une voix demandée que le serveur ne propose pas est remplacée par celle du profil de l'utilisateur, puis par `DEFAULT_VOICE`, sans erreur. Le serveur de phonon produit du PCM à 24 kHz (`TTS_SAMPLE_RATE`), et dictee le convertit dans le format demandé. dictee ne confie au serveur de voix que `TTS_MAX_CONCURRENT` synthèses à la fois (une par défaut) et met les autres en attente.

### Limites

| Limite | Valeur | Réglage |
|---|---|---|
| Durée d'un audio, tous modes | 2 heures | Constante du code |
| Taille d'un envoi | 300 Mo | `MAX_UPLOAD_MB` |
| Audio long | Plus de 600 s | `LONG_AUDIO_SECONDS` |
| Tâches longues | 1 en cours et 3 en attente, puis 429 `long_audio_busy` | `MAX_QUEUED_LONG` |
| Conservation d'un résultat | 24 heures après la fin de la tâche | `TASK_RETENTION_HOURS` |
| Session de dictée en direct | 2 heures d'audio reçu, ou 30 minutes sans événement du client | Constantes du code |
| Calculs de transcription en même temps | 1 réunion et 2 parties de 30 s au plus | Constantes du code |

Une tâche est longue quand son audio dépasse `LONG_AUDIO_SECONDS`. Une tâche courte part tout de suite, sans attendre les longues, alors que les tâches longues passent une à la fois, dans l'ordre d'arrivée. Chaque prise de parole d'un appel vocal devient aussi une tâche de dictee, effacée après `TASK_RETENTION_HOURS`.

## Licences

Les modèles et les moteurs du déploiement visé ont chacun leur licence, que dictee ne modifie pas.

| Composant | Licence | À retenir |
|---|---|---|
| Cohere Transcribe 2 Nano (transcription), en GGUF par `handy-computer` | Apache 2.0 | |
| Nemotron 3 Diarization (locuteurs) | OpenMDW 1.1 | |
| TinyASR (dictée en direct) | Apache 2.0 | Les modèles ont surtout été entraînés sur YODAS v3 (CC BY 3.0). |
| blood-stt, la bibliothèque `ears` | Apache 2.0 | Réécriture en Blood de parties de tinyasr, avec le détail dans son `THIRD-PARTY.md`. |
| phonon-40m-fr (voix) | CC BY-NC 4.0 | L'usage commercial est interdit, et le téléchargement exige d'accepter les conditions du dépôt Hugging Face. |
| ptts, le serveur de voix | MIT ou Apache-2.0 | |
| Silero VAD (détection de voix), distribué par le dépôt de TinyASR | MIT | |
