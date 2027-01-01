# Portage de dictee-server en Blood : contrat

Ce document fixe ce que le portage doit rendre, et `PLAN.md` décrit comment on y arrive. Les questions de cadrage ont été tranchées le 28 décembre 2026.

## 1. Périmètre

| Élément | Décision |
|---|---|
| `dictee/` | Porté en Blood, avec ses tests. |
| `s2s/gate/` | Porté en Blood, avec ses tests. |
| `crispasr/pull-models.sh` et `serve.sh` | Portés en Blood. |
| `integration/`, `s2s/compat_test.py`, `s2s/probe_litellm.py`, `scripts/` | Portés en Blood, dans `tools/`. |
| `Makefile` | Supprimé. Ses commandes passent dans `tools/`. |
| `s2s/Dockerfile`, `s2s/conversation.yaml` | Gardés tels quels, car l'image installe un logiciel tiers en Python. |
| CrispASR, phonon, `ffmpeg` | Gardés comme programmes externes. |
| `docs/superpowers/` | Inchangé. |
| Tests avec le client Python d'OpenAI | Abandonnés pour le moment. Des tests en Blood couvrent les échanges de base. |

Le portage n'ajoute que deux choses, toutes deux demandées par le mainteneur : la commande `healthcheck` et htmx sur la page de configuration. Un bug de l'original est reproduit, puis signalé dans le rapport.

## 2. Écarts acceptés

- **ECA-01.** L'en-tête `server: uvicorn` et les lignes de démarrage et d'arrêt d'uvicorn disparaissent.
- **ECA-02.** La réponse à une requête HTTP mal formée, qu'uvicorn refusait avant dictee, peut changer.
- **ECA-03.** Le nombre de connexions simultanées est limité à environ 250.
- **ECA-04.** Les appels HTTPS sortants exigent TLS 1.3.
- **ECA-05.** `dictee healthcheck` et `gate healthcheck` interrogent le serveur local. Ils sortent avec 0 s'il répond, et avec 1 sinon.
- **ECA-06.** La page charge htmx (voir la section 5). `WEB-07` et `WEB-08` changent donc sur deux points : la CSP gagne `script-src 'self'; connect-src 'self'`, et la page contient un script servi par dictee. Le HTML gagne les attributs de htmx, et ses espaces entre balises peuvent changer.
- **ECA-07.** `RT-01` et `FMT-09` ne sont plus vérifiés avec le client Python d'OpenAI, mais sur les messages eux-mêmes.
- **ECA-08.** Les commandes `make` sont remplacées par `blood run tools.main -- <commande>`.
- **ECA-09.** Les comportements `(interne)` décrivent l'ancien code. Leur effet observable est obligatoire, mais pas leur mécanisme.
- **ECA-10.** Une clé révoquée peut être supprimée (`WEB-20`), ce que la version Python ne proposait pas. Les enregistrements de `WEB-08` et de `WEB-13` qui montrent une clé révoquée portent donc le bouton « Supprimer » et ne valent plus pour la version Python.
- **ECA-11.** Le renvoi 307 d'une barre finale en trop est relatif (`/v1/models`), alors que la version Python donnait une adresse en `http://`. Derrière le proxy HTTPS, cette adresse pouvait faire partir la clé d'API en clair. Les enregistrements de `AUTH-09`, `WEB-07` et `WEB-10` portent l'adresse relative.
- **ECA-12.** Un retour du fournisseur d'identité sans `id_token` est refusé, et un `state` de plus d'une heure aussi. La version Python acceptait les deux, sans contrôler le `nonce` dans le premier cas. Les enregistrements `WEB-04/sans-id-token` et `WEB-04/state-perime` portent le refus.
- **ECA-13.** Quand plus de la moitié des travailleurs attendent la suite d'un envoi, une pause de plus de dix secondes dans l'un d'eux ferme sa connexion. En dessous, un envoi peut s'arrêter une heure.
- **ECA-14.** dictee refuse de démarrer, avec le code 1, si le système lui laisse moins de 44 fils.
- **ECA-15.** Une base en panne à la fin d'une tâche ne la fait plus échouer : dictee réessaie d'écrire sa fin jusqu'au retour de la base ou à l'arrêt.
- **ECA-16.** Le relais refuse par un 400 une offre SDP de plus de 64 sections `m=`.
- **ECA-17.** Le ménage efface l'audio d'une tâche finie qu'un arrêt a laissé, alors que la version Python le gardait jusqu'à l'expiration. L'enregistrement `EXE-12/menage-au-demarrage` porte ce dossier absent.
- **ECA-18.** La déconnexion révoque les copies du cookie, alors que la version Python les acceptait jusqu'à la fin de la session. La base garde dans la table `closed_sessions` l'empreinte de la session déconnectée jusqu'à son échéance. Les enregistrements `DB-07/version-1` et `DB-07/sans-version` portent cette table et son index automatique, `DB-07/version-future-sans-les-taches` porte la table, et `WEB-16/deconnexion` porte le refus de l'ancien cookie.

Tous les autres comportements de la section 8 sont obligatoires.

## 3. Compatibilité

- La base existante s'ouvre sans conversion, et l'ancienne version peut la rouvrir après la nouvelle. Le schéma reste en `user_version` 2 et le journal de SQLite reste en mode `DELETE`.
- Les clés `dk_`, les empreintes des réglages et les identifiants de tâches gardent leur forme.
- Le cookie de session garde le format de Starlette, donc personne ne se reconnecte.
- Les noms et les valeurs par défaut des variables d'environnement ne changent pas.
- Les dossiers `dictee`, `s2s`, `s2s/gate` et `crispasr` restent des contextes de construction autonomes, et leur étape finale garde son nom, car la plateforme de déploiement les construit un par un.

## 4. Plateformes et performance

- La cible est Linux x86_64 et arm64. L'image x86_64 est testée dans l'environnement de travail, et l'image arm64 l'est sur une machine arm64 si `integration` peut y tourner.
- Les images `dictee` et `crispasr` partent de Debian slim, car le binaire de CrispASR est lié à la glibc et ne tourne pas sur Alpine. L'image du relais part d'Alpine avec un binaire lié à musl.
- Sur le banc, la version Blood n'est ni plus lente ni plus gourmande en mémoire que l'original. On compare la médiane de cinq passages, avec 10 % de tolérance.

## 5. Architecture

- **Workspace.** `workspace.blood` réunit `dictee`, `s2s/gate`, `crispasr`, `tools` et `bench`. Il épingle `toolchain: "0.0.28"` pour tous les paquets.
- **Serveur.** Une tâche accepte les connexions et les donne à un nombre fixe de tâches de travail par un `Channel`. Les fonctions sans entrée-sortie de `pkg/http` lisent et écrivent le protocole, ce qui garde l'envoi de 300 Mo sur le disque et non en mémoire.
- **Services.** L'horloge, le hasard, la base, les moteurs et les appels HTTP passent par des services (`needs`), que les tests remplacent. Les erreurs attendues passent par `fails`.
- **Moteurs.** Trois services portent les rôles de transcription, de dictée en direct et de voix. Les routes ne nomment aucun moteur.
- **Page.** Le HTML est rendu par le serveur avec `pkg/html`. htmx 2.0.11 (licence 0BSD) est copié dans le dépôt avec sa licence. `hx-boost` envoie les formulaires des clés et des réglages sans recharger la page, et les routes gardent leurs réponses. La page fonctionne aussi sans JavaScript. La connexion et la déconnexion restent des navigations normales. L'historique de htmx est coupé (`historyCacheSize: 0`), pour qu'une nouvelle clé ne soit jamais gardée par le navigateur, et l'évaluation de code et les styles ajoutés par htmx le sont aussi.

## 6. Dépendances

| Avant | Après |
|---|---|
| Starlette, uvicorn, httpx, websockets, aiohttp | `http`, `http.tls` |
| python-multipart | Code du dépôt, qui lit le fichier au fil de l'envoi |
| authlib, joserfc | `jwt` pour le jeton, `tls` pour les signatures RS256 et ES256 |
| itsdangerous | `std.crypto` et `std.enc` |
| jinja2 | `html` |
| sqlite3 | `sql`, `sql.sqlite` |
| re | `regex` |
| pytest | `blood test` |

Tous ces paquets sont officiels et verrouillés sur le tag `v0.0.28`. Aucun paquet tiers n'est retenu. Si un besoin apparaît, le seuil est de 50 étoiles, avec les autres conditions de la mission. Aucune dépendance native n'est admise.

## 7. Fichiers non Blood autorisés à la fin

- `dictee/Dockerfile`, `crispasr/Dockerfile`, `s2s/Dockerfile`, `s2s/gate/Dockerfile`, `.dockerignore` et `.gitignore`.
- `.github/workflows/*.yml`, `compose.integration.yaml` et `s2s/conversation.yaml`.
- `s2s/mounts-conversation.json`, et les fichiers JSON, texte, audio et `package.lock` qui servent de données.
- `htmx.min.js`, sa licence et les images. La feuille de style et la police viennent du paquet `stack_ui_web`.
- Les fichiers Markdown et tout `docs/`.
- Le SQL écrit dans le code Blood, et les deux commandes Python que `tools` lance dans l'image `s2s` pour la contrôler.

## 8. Comportements

Chaque comportement a au moins un cas du banc ou un test Blood qui porte son numéro. La source citée est le fichier de test de l'original. Les lignes qui suivent complètent ce que ces tests ne fixent pas.

### Compléments lus dans le code (CPL)

- `CPL-01` dictee écoute sur `0.0.0.0:8000` et n'écrit pas de journal d'accès.
- `CPL-02` Une route qui accepte GET accepte aussi HEAD.
- `CPL-03` Les fichiers fixes portent `Cache-Control: public, max-age=86400`.
- `CPL-04` Le journal sort sur la sortie d'erreur, sous la forme date, niveau, nom et message.
- `CPL-05` Une erreur de configuration sort avec le code 1. Après un SIGTERM et un arrêt propre, le code de sortie est 143.
- `CPL-06` La session dure 14 jours à partir de la connexion, même si la page réécrit son cookie.
- `CPL-07` Le relais écoute sur le port 8080 et parle au service `ws://conversation:8765`, avec le même chemin.
- `CPL-08` `pull-models` ne retélécharge pas un fichier conforme, refuse une empreinte inattendue avec le code 1 et n'installe un fichier qu'une fois vérifié. `serve` lance `crispasr` à sa place, avec les mêmes arguments. Une variable absente est nommée sur la sortie d'erreur, avec le code 1.
- `CPL-09` La copie de Stack UI refuse un clone modifié, remplace l'adresse de la police et écrit la version copiée.
- `CPL-10` L'outil qui fabrique le `.env` de test s'arrête avant d'écrire si `HF_TOKEN` ou `PTTS_MODEL` manque.

### Configuration (CFG)

- `CFG-01` Les variables LITELLM_URL, LITELLM_API_KEY, OPENWEBUI_SERVICE_KEY, OIDC_ISSUER, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, PUBLIC_URL et SESSION_SECRET sont obligatoires, et toutes les absentes sont nommées dans une seule erreur « missing required environment variables: A, B ». † (source : test_settings.py)
- `CFG-02` CRISPASR_API_KEY est obligatoire quand STT_ENGINE vaut `crispasr`, nommé ou par défaut. Une variable vide ou faite d'espaces compte comme absente. (source : test_settings.py, test_engines.py)
- `CFG-03` Une erreur de configuration arrête le processus au lancement avec « configuration error: … ». † (source : `dictee/src/dictee/__main__.py`, sans test)
- `CFG-04` Les valeurs par défaut générales sont CLEANUP_MODEL `simple`, DEFAULT_VOICE `Lucien`, LONG_AUDIO_SECONDS 600.0, MAX_UPLOAD_MB 300, MAX_QUEUED_LONG 3, TASK_RETENTION_HOURS 24.0 et DB_PATH `/data/dictee.db`. Les valeurs par défaut du moteur de fichiers sont CRISPASR_URL `http://crispasr:8080` et DIAR_METHOD `sortformer`. (source : test_settings.py)
- `CFG-05` Les valeurs par défaut de la dictée en direct sont LIVE_COMMAND `crispasr`, LIVE_MODEL_PATH `/models/current/asr.gguf`, LIVE_VAD_MODEL_PATH `/models/current/vad.bin`, LIVE_MAX_SESSIONS 2, LIVE_THREADS 4 et LIVE_STREAM_ARGS vide. Les valeurs par défaut de la voix sont TTS_URL `http://phonon:8880`, TTS_SAMPLE_RATE 24000 et TTS_MAX_CONCURRENT 1. (source : test_settings.py)
- `CFG-06` Un nombre illisible est refusé en nommant la variable, sous la forme « MAX_UPLOAD_MB must be a int, got '…' » ; TASK_RETENTION_HOURS accepte un nombre fractionnaire comme 1.5. TTS_MAX_CONCURRENT et LIVE_MAX_SESSIONS inférieurs à 1 sont refusés par « {NOM} must be at least 1 », et 1 est accepté. † (source : test_settings.py)
- `CFG-07` STT_ENGINE n'accepte que `crispasr`, LIVE_ENGINE que `crispasr-stream` et TTS_ENGINE que `openai` ; toute autre valeur, `nemo` compris, donne « {VAR} must be one of {acceptés}, got 'foo' ». (source : test_settings.py, test_engines.py)
- `CFG-08` Le dossier des tâches est `tasks`, à côté du fichier de la base. (source : test_settings.py)
- `CFG-09` LIVE_STREAM_ARGS se découpe comme une ligne de shell, guillemets respectés (`--keep 'a b'` donne deux arguments). (source : test_engines.py)
- `CFG-10` `(interne)` Les réglages sont immuables une fois lus. (source : test_settings.py)
- `CFG-11` `(interne)` La fabrique construit un adaptateur distinct par rôle et refuse un nom de moteur inconnu en nommant sa variable. Un moteur de fichiers qui ne marque pas les personnes est refusé au démarrage par un message qui cite STT_ENGINE et `dictee-diarize`. (source : test_engines.py)

### Authentification et enveloppe d'erreur (AUTH)

- `AUTH-01` Une clé personnelle `dk_…` dans `Authorization: Bearer` désigne le compte de son propriétaire, et l'en-tête X-OpenWebUI-User-Email est alors ignoré. (source : test_auth.py)
- `AUTH-02` La clé de service avec un email connu, comparé sans la casse, désigne ce compte. La clé de service avec un email absent, vide ou inconnu désigne les valeurs par défaut, sans erreur. (source : test_auth.py)
- `AUTH-03` Le mot `Bearer` est reconnu dans toutes les casses. (source : test_auth.py)
- `AUTH-04` Un en-tête absent, vide, `Bearer` seul, `Bearer ` ou d'un autre schéma (`Basic …`) donne 401 `invalid_api_key`, type `invalid_request_error`, param null. Une clé inconnue, révoquée, ou la clé de service suivie d'un caractère de trop donne le même 401 `invalid_api_key`, dont le message ne cite jamais la clé. (source : test_auth.py)
- `AUTH-05` L'en-tête d'email sans clé valide ne désigne jamais un compte. (source : test_auth.py)
- `AUTH-06` Toute route HTTP `/v1`, quelle que soit sa méthode utile, répond 401 avant de lire le corps. (source : test_app.py, test_transcriptions.py, test_speech.py)
- `AUTH-07` Le cookie de session de la page n'ouvre aucune route `/v1`, et `/v1` ne pose aucun cookie. (source : test_web.py)
- `AUTH-08` Toute erreur de l'API a la forme `{"error":{"message","type","param","code"}}`, avec les quatre champs toujours présents, null compris. (source : test_errors.py, test_app.py)
- `AUTH-09` Une route inconnue donne 404 « Not Found », type `invalid_request_error`, code null. Une méthode refusée (POST /health) donne 405 « Method Not Allowed » et garde l'en-tête `Allow`, qui contient GET. (source : test_app.py)
- `AUTH-10` Une exception imprévue donne 500 « The server failed to process the request. », type `server_error`, param et code null, sans rien révéler de sa cause. (source : test_errors.py, test_app.py)
- `AUTH-11` Un moteur saturé donne 429, type `rate_limit_error`, code `overloaded`, « The speech engine is busy, try again shortly. ». Un moteur indisponible ou en erreur donne 502, type `server_error`, code `upstream_error`, « The speech engine did not answer correctly. », sans jamais citer le message du moteur. (source : test_errors.py)
- `AUTH-12` GET /health répond 200 `{"status":"ok"}` sans clé. (source : test_app.py)
- `AUTH-13` GET /v1/models rend `object: "list"` et, dans cet ordre, `dictee`, `dictee-clean`, `dictee-diarize`, chacun avec `object: "model"`, `created: 0`, `owned_by: "dictee"`. (source : test_app.py)

### Base de données (DB)

- `DB-01` Une clé créée commence par `dk_`, compte au moins 40 caractères et diffère de toute autre. La base ne garde d'une clé que son SHA-256 hexadécimal et un préfixe de 10 caractères. (source : test_db.py)
- `DB-02` La date de dernier usage est null à la création, puis renseignée à chaque usage. (source : test_db.py)
- `DB-03` Révoquer une clé réussit une fois ; une seconde révocation échoue et garde la première date. Un compte ne liste que ses clés et ne peut pas révoquer celle d'un autre. (source : test_db.py)
- `DB-04` Les dates des comptes et des clés sont en ISO 8601 UTC. (source : test_db.py)
- `DB-05` Un `sub` déjà connu garde son numéro de compte et met à jour son email ; la recherche par email ignore la casse. (source : test_db.py)
- `DB-06` Les réglages valent des chaînes vides par défaut, un enregistrement partiel garde les autres champs, et `""` efface un champ. (source : test_db.py)
- `DB-07` Le schéma porte `user_version` 2 ; une base en version 1 gagne les tables `tasks` et `task_chunks` et garde ses comptes. Une base ancienne sans version (0) passe à 2 à l'ouverture, et une version plus récente (7) est laissée telle quelle. (source : test_db.py)
- `DB-08` Le dossier parent de la base est créé au besoin, et les données survivent à la réouverture. (source : test_db.py)

### Glossaire et réglages du compte (GLO)

- `GLO-01` Une ligne `Terme (souvent entendu : a, b)` ou `Terme (often heard as: a, b)` donne un terme et ses variantes, sans tenir compte de la casse ni des espaces du marqueur. Les lignes vides et celles qui commencent par `#` sont ignorées, CRLF est accepté, et toute autre parenthèse reste dans le terme. (source : test_profile.py)
- `GLO-02` Une ligne mal formée de 100 000 espaces se lit en moins d'une seconde. (source : test_profile.py)
- `GLO-03` Un réglage vide ou fait d'espaces prend sa valeur par défaut, indépendamment des autres. Les consignes par défaut commencent par « You clean up raw speech-to-text transcripts. » et finissent par « Return only the cleaned transcript. », sans espace de bord. (source : test_profile.py)
- `GLO-04` Un glossaire ou un `prompt` de plus de 20 000 caractères ou de plus de 500 lignes est trop grand ; ces bornes sont incluses. (source : test_profile.py)
- `GLO-05` Le `prompt` d'une requête se lit comme un glossaire dont on retire les phrases : une entrée de plus de 5 mots ou finissant par `.`, `!` ou `?` est ignorée, `Node.js` et `Model Context Protocol` sont gardés. Les termes du `prompt` s'ajoutent après ceux du compte, dans leur ordre et sans doublon. (source : test_profile.py)
- `GLO-06` Le bloc envoyé au LLM est `Glossary:\n- Terme (often heard as: x, y)\n- Autre`, et une chaîne vide sans terme. (source : test_profile.py)
- `GLO-07` Une variante est remplacée par son terme sans tenir compte de la casse, accents compris, dans le texte comme dans les mots. Une variante n'est remplacée que bornée par autre chose qu'un caractère de mot, et ses caractères spéciaux sont littéraux. (source : test_glossary.py)
- `GLO-08` La variante la plus longue l'emporte, et une variante répétée dans un même mot est remplacée partout. (source : test_glossary.py)
- `GLO-09` Une variante de plusieurs mots devient un seul mot, du début du premier à la fin du dernier, avec la personne du premier. (source : test_glossary.py)
- `GLO-10` L'élision, le préfixe à trait d'union et la ponctuation collés à la variante sont gardés, et les apostrophes `'` et `’` se valent dans la comparaison. Un glossaire sans variante laisse le texte et les mots inchangés. (source : test_glossary.py)
- `GLO-11` `(interne)` Un mot qui ne porte aucune variante n'essaie aucun des motifs. (source : test_glossary.py)

### Reformulation (CLN)

- `CLN-01` dictee appelle `POST {LITELLM_URL}/chat/completions` avec une clé Bearer, le modèle de CLEANUP_MODEL, `temperature` 0 et aucun `reasoning_effort`, dans un délai de 12 s. (source : test_cleanup.py)
- `CLN-02` Le message système vaut les consignes, suivies de `\n` et du bloc du glossaire s'il existe, et le message utilisateur vaut `<transcript>\n…\n</transcript>`. (source : test_cleanup.py)
- `CLN-03` Un texte de moins de 4 mots (décision `short`) ou de plus de 400 mots (`long`) ne part pas au LLM ; 4 et 400 partent. (source : test_cleanup.py)
- `CLN-04` La réponse n'est gardée que si sa longueur vaut de 0,6 à 1,4 fois celle du brut, bornes incluses ; sinon la décision est `ratio` et le texte est brut. (source : test_cleanup.py)
- `CLN-05` Les balises `<transcript>` qui entourent la réponse et les espaces de bord sont retirées. (source : test_cleanup.py)
- `CLN-06` Un délai dépassé donne `llm_timeout`, une panne de connexion, un statut d'erreur (même avec un corps valide) ou un corps mal formé `llm_failed`, une réponse vide `llm_empty`, et le texte brut est rendu dans tous ces cas. (source : test_cleanup.py)

### Envoi et décodage (ENV)

- `ENV-01` Un corps plus grand que MAX_UPLOAD_MB donne 413 `payload_too_large`, param `file`, « The request body is larger than the limit of N MB. », avec ou sans Content-Length. † (source : test_transcriptions.py)
- `ENV-02` Un corps qui n'est pas du multipart donne 400 « Send the request as multipart/form-data. », et un multipart illisible 400 « The multipart body is malformed. ». Un champ texte de 2 Mio donne 400 (la limite est de 1 Mio par champ, « A form field is too large. »). † (source : test_transcriptions.py)
- `ENV-03` Sans partie `file`, la réponse est 400 `missing_required_parameter`, param `file`, « Missing required parameter: 'file'. ». † (source : test_transcriptions.py)
- `ENV-04` Les champs placés avant le fichier sont validés avant la lecture de l'audio, et ceux placés après sont validés aussi. (source : test_transcriptions.py)
- `ENV-05` `stream` et `background` n'acceptent que `true` et `false`, en toutes casses ; sinon 400 « {champ} must be 'true' or 'false'. », param du champ. `stream=true` avec `background=true` donne 400 `unsupported_combination`, param `background`, quel que soit l'ordre des champs, sans créer de tâche. † (source : test_transcriptions.py)
- `ENV-06` Les conteneurs mp3, m4a (index à la fin), mp4, 3gp, ogg, webm, flac, aac, aiff, caf, w64, wav et amr sont acceptés. Une playlist HLS ou une liste concat qui désigne des fichiers locaux est refusée. (source : test_audio.py)
- `ENV-07` L'audio décodé est un WAV PCM 16 bits mono à 16 kHz avec un en-tête canonique de 44 octets. (source : test_audio.py)
- `ENV-08` Un fichier illisible, vide, sans échantillon ou de durée nulle donne 422 `invalid_audio`, param `file`, « The audio file could not be read. », sans citer ffmpeg ni un chemin. † (source : test_audio.py, test_transcriptions.py)
- `ENV-09` Un audio de 7200 s est accepté, et un audio plus long donne 400 `audio_too_long`, param `file`, « The audio is longer than 120 minutes. ». (source : test_audio.py, test_transcriptions.py)
- `ENV-10` Un client qui raccroche pendant l'envoi est journalisé avec le statut 499. (source : test_transcriptions.py)
- `ENV-11` Un envoi refusé ne laisse ni tâche, ni dossier, ni fichier temporaire, et rend sa place dans la file longue. Un dossier temporaire impossible à effacer ne change ni la réponse ni le journal. (source : test_transcriptions.py)
- `ENV-12` Le WAV d'une tâche est `{dossier des tâches}/{id}/audio.wav`, seul dans son dossier, et disparaît à la fin de la tâche. (source : test_transcriptions.py, test_runner.py)
- `ENV-13` `(interne)` Le décodage garde une mémoire constante, appelle une seule fois le rappel de l'audio long, et tue ffmpeg au délai ou à l'annulation sans laisser de fichier. (source : test_audio.py)

### Transcription (TRX)

- `TRX-01` Tout nom de modèle est accepté : `dictee-diarize` et `gpt-4o-transcribe-diarize` donnent les locuteurs, `dictee-clean` la reformulation, tout autre nom le texte brut. Le format `diarized_json` force les locuteurs pour tout modèle. (source : test_modes.py, test_transcriptions.py)
- `TRX-02` `dictee-clean` ne reformule qu'en `json` et `text` ; dans les autres formats il rend le texte brut. (source : test_modes.py, test_transcriptions.py)
- `TRX-03` Les formats acceptés sont json (défaut), text, srt, vtt, verbose_json et diarized_json, sensibles à la casse ; un autre donne 400, param `response_format`, code null, « Unsupported response_format 'x'. Use one of: json, text, srt, vtt, verbose_json, diarized_json. ». † (source : test_modes.py, test_transcriptions.py)
- `TRX-04` Une langue est faite de deux lettres ASCII, avec une région facultative de deux lettres (`fr-FR`), dans toutes les casses, et le moteur reçoit le code ISO en minuscules. Une langue absente, vide ou `auto` (toutes casses) part `auto` au moteur et la réponse l'annonce `und`. (source : test_modes.py, test_transcriptions.py)
- `TRX-05` Les valeurs `french`, `f`, `fra`, `fr_FR`, `fr-FRA`, `fr-`, `-fr`, `1f`, `é`, `und`, `automatic` et tout code entouré d'espaces donnent 400, param `language`, code null. (source : test_modes.py)
- `TRX-06` Sans `stream`, la requête passe par une tâche enregistrée et attend sa fin, sans demander ni personnes ni texte partiel sauf en mode réunion. Une réunion part au moteur en une seule session qui couvre tout l'audio, avec les personnes. (source : test_transcriptions.py, test_processing.py)
- `TRX-07` Le moteur reçoit les termes du compte, puis les nouveaux termes du `prompt` ; un `prompt` blanc équivaut à une absence et ses phrases sont retirées. Les termes du `prompt` entrent aussi dans le glossaire de la reformulation. (source : test_transcriptions.py)
- `TRX-08` Un `prompt` trop grand donne 400 `invalid_value`, param `prompt`, « prompt is limited to 20000 characters and 500 lines. ». † (source : test_transcriptions.py)
- `TRX-09` Les phrases finales vides sont omises et les autres jointes par une seule espace. (source : test_transcriptions.py, test_processing.py)
- `TRX-10` En mode réunion, des mots sans personne sont tous attribués à `A`. (source : test_transcriptions.py)
- `TRX-11` Les granularités se donnent par `timestamp_granularities[]` ou `timestamp_granularities`, et valent `segment` par défaut. (source : test_transcriptions.py)
- `TRX-12` Un silence donne un texte vide dans tous les modes, avec 200 et sans segment. (source : test_transcriptions.py)
- `TRX-13` `chunking_strategy` est accepté et ignoré. (source : test_transcriptions.py)
- `TRX-14` Une transcription courte aboutit pendant qu'une longue tourne, et une seconde longue attend la première. Au-delà d'une longue en cours et de MAX_QUEUED_LONG en attente, l'envoi, flux ou tâche, donne 429 `long_audio_busy`, type `rate_limit_error`, « Another long transcription is already waiting, try again later. », dès le décodage. (source : test_transcriptions.py, test_runner.py)
- `TRX-15` Un client qui raccroche sans `stream` est journalisé 499 et sa tâche continue. `background=true` rend 200 et l'objet de la tâche aussitôt, sans attendre le moteur. (source : test_transcriptions.py, test_tasks_api.py)

### Formats (FMT)

- `FMT-01` `json` rend `{"text": …}` en `application/json`, accents non échappés. `text` et `srt` partent en `text/plain; charset=utf-8`, et `vtt` en `text/vtt; charset=utf-8`. (source : test_formats.py)
- `FMT-02` Avec locuteurs, `json` et `text` rendent un paragraphe par tour, `A : …\n\nB : …`. (source : test_formats.py)
- `FMT-03` Un sous-titre se ferme après un mot qui finit par `.`, `?`, `!` ou `…`, mais pas après une virgule, un point-virgule ou un deux-points. (source : test_formats.py)
- `FMT-04` Un sous-titre dure au plus 7 s et compte au plus 84 caractères, bornes incluses ; un mot trop long reste seul dans le sien. Un sous-titre se ferme au changement de personne, seulement quand la transcription a des segments. (source : test_formats.py)
- `FMT-05` Le SRT est fait de blocs `1\n00:00:00,000 --> 00:00:01,200\nA : texte\n`, séparés par une ligne vide, avec un seul `\n` final. (source : test_formats.py)
- `FMT-06` Les instants SRT et VTT sont arrondis à la milliseconde (1.2346 donne `,235`) et comptent les heures. Le SRT n'a pas de préfixe de personne quand il n'y a pas de segments ou que les mots n'ont pas de personne. (source : test_formats.py)
- `FMT-07` Le VTT commence par `WEBVTT\n\n`, note la personne par `<v A>` et sépare les millisecondes par un point. Le VTT échappe `&` et `<`, alors que le SRT garde ces caractères. (source : test_formats.py)
- `FMT-08` `verbose_json` rend `task: "transcribe"`, `language` en code ISO, `duration` et `text`, et n'ajoute `words` ou `segments` que s'ils sont demandés. Un mot de `verbose_json` porte `word`, `start` et `end`. (source : test_formats.py)
- `FMT-09` Un segment de `verbose_json` porte `id`, `seek` 0, `start`, `end`, `text`, `tokens` [], puis `temperature`, `avg_logprob`, `compression_ratio` et `no_speech_prob` à 0.0, et le SDK d'OpenAI l'accepte. (source : test_formats.py)
- `FMT-10` Les instants et la durée en JSON sont arrondis à 3 décimales (1.23456 donne 1.235). (source : test_formats.py)
- `FMT-11` `diarized_json` rend `task`, `duration`, `text` sans étiquette et des segments `{type: "transcript.text.segment", id: "seg_N", start, end, speaker, text}`. (source : test_formats.py)
- `FMT-12` Une transcription vide donne un corps vide en `text` et `srt`, et `WEBVTT\n\n` en `vtt`. (source : test_formats.py)
- `FMT-13` Les personnes s'appellent A à Z dans l'ordre de leur première apparition, puis S27, S28. Un mot sans personne prend celle du mot précédent, et les premiers mots prennent la première personne qui suit. (source : test_speakers.py)
- `FMT-14` Les mots consécutifs d'une même personne forment un segment, et une personne qui revient en ouvre un nouveau, numéroté depuis `seg_0`. (source : test_speakers.py)
- `FMT-15` `(interne)` Grouper en segments des mots sans personne lève `ValueError`. (source : test_speakers.py)

### Flux SSE (SSE)

- `SSE-01` Chaque événement s'écrit `data: {"type": "transcript.text.delta", "delta": "Bon"}\n\n`, avec une espace après `:` et `,`, accents non échappés et retours à la ligne échappés. (source : test_formats.py)
- `SSE-02` La réponse est en `text/event-stream`, contient `transcript.text.delta`, `transcript.text.segment` et un `transcript.text.done` final `{type, text}`, et n'émet pas `[DONE]`. (source : test_formats.py, test_transcriptions.py)
- `SSE-03` Sans texte partiel, un delta part par phrase finale, précédé d'une espace à partir du deuxième. Avec des textes partiels, chacun part en delta, puis le reste de la phrase finale. (source : test_transcriptions.py)
- `SSE-04` Une phrase finale qui contredit les deltas envoyés n'ajoute rien, et `done` fait foi. Aucun delta n'est fait que d'espaces, et la concaténation n'a ni espace de tête ni espace double. (source : test_transcriptions.py)
- `SSE-05` Le glossaire corrige `done` et les phrases sans texte partiel ; après des partiels, le reste se calcule sur le texte brut du moteur. (source : test_transcriptions.py)
- `SSE-06` En mode réunion, les segments partent après les deltas et avant `done`. Avec la reformulation, un seul delta porte le texte entier avant `done`, et aucun texte partiel n'est demandé au moteur. (source : test_transcriptions.py)
- `SSE-07` La réponse s'ouvre au premier texte partiel, sans attendre la fin. (source : test_transcriptions.py)
- `SSE-08` Une panne avant le premier delta donne une réponse JSON 429 ou 502 ordinaire. Une panne après le premier delta garde le statut 200 et envoie `{"type": "error", "error": {message, type, param, code}}`. (source : test_transcriptions.py, test_formats.py)
- `SSE-09` Un silence n'envoie que `done` avec un texte vide. Un flux ne crée ni ne rejoint aucune tâche. (source : test_transcriptions.py)
- `SSE-10` Un client qui part en plein flux ferme la session du moteur, libère la place longue et est journalisé 499. (source : test_transcriptions.py, test_lifecycle.py)

### Tâches (TSK)

- `TSK-01` L'objet tâche porte `id`, `object: "audio.transcription.task"`, `status`, `model`, `created_at`, `completed_at`, `expires_at`, `duration`, `progress`, `error` et `output`. Les statuts sont `queued`, `in_progress`, `completed`, `failed` et `cancelled`. (source : test_tasks_api.py, test_taskstore.py)
- `TSK-02` Les trois dates sont des secondes Unix entières, et `progress` est arrondi à 3 décimales. (source : test_tasks_api.py)
- `TSK-03` `output` est un objet pour les formats JSON, une chaîne pour les autres, et null tant que la tâche n'a pas réussi. Une tâche en échec porte `error: {code, message}`, et `error` vaut null sinon. (source : test_tasks_api.py)
- `TSK-04` GET /v1/audio/transcriptions/{id} rend 200 au propriétaire ; une tâche inconnue, expirée ou d'un autre compte donne 404 `not_found`, « No transcription task found with id 'trn_x'. ». Les tâches sans compte ne se lisent qu'avec la clé de service en valeurs par défaut. (source : test_tasks_api.py)
- `TSK-05` `?response_format=` et `?timestamp_granularities[]=` changent le rendu de cette lecture sans modifier la tâche. (source : test_tasks_api.py)
- `TSK-06` Demander `diarized_json` à une tâche brute, ou autre chose que `json` et `text` à une tâche reformulée, donne 400 `incompatible_response_format`, param `response_format`. À la lecture, un format inconnu donne 400 param `response_format`, et une granularité inconnue ou jointe à un autre format que `verbose_json` donne 400 « Unsupported timestamp granularities. », param `timestamp_granularities`. † (source : test_tasks_api.py)
- `TSK-07` Les erreurs 401 et 404 passent avant ces erreurs 400. (source : test_tasks_api.py)
- `TSK-08` POST /v1/audio/transcriptions/{id}/cancel rend 200 et l'objet `cancelled`, est idempotent, laisse une tâche finie inchangée, et donne 404 pour une tâche invisible ou disparue. (source : test_tasks_api.py)
- `TSK-09` Une requête synchrone reçoit l'échec de sa tâche avec son statut : `overloaded` 429, `upstream_error` 502, `server_error` et `interrupted` 500. Une requête synchrone dont la tâche est annulée reçoit 409 `task_cancelled`, « The transcription task was cancelled. ». (source : test_tasks_api.py, test_transcriptions.py)
- `TSK-10` Un envoi identique (mêmes octets, propriétaire, langue, mode, glossaire et, pour `dictee-clean`, consignes) rejoint la tâche en file, en cours ou réussie, sans nouvelle transcription, et chaque requête reçoit son format. (source : test_transcriptions.py, test_taskstore.py)
- `TSK-11` Une tâche en échec, annulée ou expirée n'est jamais rejointe ; parmi plusieurs candidates, la plus récente l'emporte. Une tâche reformulée finie en `llm_timeout`, `llm_failed`, `llm_empty` ou `ratio` n'est pas rejointe, alors que `cleaned`, `short` et `long` le sont, même derrière un repli plus récent. (source : test_taskstore.py, test_transcriptions.py)
- `TSK-12` Un identifiant est `trn_` suivi de 26 caractères de Crockford, triables dans l'ordre de création à la milliseconde. (source : test_taskstore.py)
- `TSK-13` Une tâche finie est expirée dès que l'heure atteint `expires_at` (borne incluse), et une tâche non finie n'expire jamais. (source : test_taskstore.py)
- `TSK-14` Les tâches anciennes, avec une langue régionale ou un champ `boost`, se relisent sans erreur. (source : test_taskstore.py)
- `TSK-15` `(interne)` Un horodatage hors de 48 bits est refusé pour un identifiant. (source : test_taskstore.py)
- `TSK-16` `(interne)` La première fin d'une tâche l'emporte, `start` compte les démarrages et garde la première date de début. `expires_at` vaut la partie entière de la fin plus la rétention. (source : test_taskstore.py)
- `TSK-17` `(interne)` Un morceau est unique par rang, remplacé s'il revient, relu dans l'ordre, et des coupes null diffèrent d'une liste vide. L'empreinte des réglages est un SHA-256 hexadécimal qui dépend de la langue, du mode, du glossaire et des consignes. (source : test_taskstore.py)

### Exécution des tâches (EXE)

- `EXE-01` Les textes des morceaux sont joints par une espace, et les instants des mots décalés du début de leur morceau. (source : test_processing.py)
- `EXE-02` L'avancement d'une tâche par morceaux est la part des morceaux finis. L'avancement d'une réunion est la part de l'audio traité, plafonnée à 1, qui ne recule jamais. (source : test_processing.py)
- `EXE-03` Un audio de 40 s ou moins passe en un seul morceau, sans recherche de silences. (source : test_processing.py)
- `EXE-04` Une reprise ne renvoie que les morceaux manquants. Une réunion interrompue recommence au début et jette les mots de la session perdue. (source : test_processing.py)
- `EXE-05` Un moteur indisponible ou saturé est réessayé 3 fois par morceau, après l'attente de sa disponibilité et la pause du rang (2, 5 puis 10 s), avant l'échec. † (source : test_processing.py)
- `EXE-06` Toute autre erreur du moteur n'est pas réessayée. Un moteur qui ne redevient pas prêt fait échouer la tâche sans compter de reprise. (source : test_processing.py)
- `EXE-07` Un audio est long au-delà strictement de LONG_AUDIO_SECONDS ; les longues passent une à une, dans l'ordre d'arrivée, et les courtes tournent ensemble. (source : test_runner.py, test_transcriptions.py)
- `EXE-08` Annuler une tâche longue efface son audio et lance aussitôt la suivante. (source : test_runner.py)
- `EXE-09` La rétention se compte depuis la fin de la tâche, qu'elle soit réussie, en échec ou annulée. (source : test_runner.py)
- `EXE-10` Au démarrage, les tâches non finies reprennent dans l'ordre de création, même au-delà de la limite de la file. Une tâche trouvée en cours après 3 démarrages échoue avec `interrupted`, « The transcription was interrupted several times. ». (source : test_runner.py)
- `EXE-11` Un arrêt laisse les tâches en file ou en cours avec leur audio, et une tâche soumise après l'arrêt reste en file. (source : test_runner.py)
- `EXE-12` Le ménage périodique (toutes les 600 s) efface les tâches expirées et, dès son passage, l'audio de toute tâche finie qu'un arrêt a laissé, ainsi que les dossiers orphelins de plus de 3600 s, garde les plus récents et survit à une erreur. † (source : test_runner.py)
- `EXE-13` `(interne)` L'avancement d'une réunion s'écrit en base au plus toutes les 5 s de temps réel. (source : test_processing.py)

### Découpe (CUT)

- `CUT-01` Un morceau dure au plus 40 s et vise 30 s : la coupe est le milieu de silence le plus proche de 30 s, entre 20 et 40 s après le début du morceau, bornes incluses. À égale distance, la coupe la plus tôt l'emporte, et sans silence dans la fenêtre la coupe tombe à 30 s exactement. (source : test_cuts.py)
- `CUT-02` Pour un autre maximum M, la cible vaut 0,75 M et le minimum 0,5 M (15 s donne 11,25 s et 7,5 s). (source : test_cuts.py)
- `CUT-03` Les morceaux couvrent tout l'audio bout à bout, quel que soit l'ordre des silences reçus. (source : test_cuts.py)
- `CUT-04` Un silence d'au moins 0,3 s sous -35 dB est repéré, un silence de 0,2 s est ignoré. (source : test_cuts.py)
- `CUT-05` `(interne)` Seules les lignes qui commencent par `[silencedetect` (ffmpeg 7) ou `[Parsed_silencedetect_0` (ffmpeg 8) sont lues, et un silence encore ouvert se ferme à la durée du fichier. Un fichier illisible ou un délai dépassé donne une erreur sans chemin ni contenu, et ffmpeg est tué. (source : test_cuts.py)

### Moteur CrispASR (CSP)

- `CSP-01` Un morceau part par `POST {CRISPASR_URL}/v1/audio/transcriptions` (barre finale retirée), avec une clé Bearer, `response_format=verbose_json`, `timestamp_granularities[]=word` et `language` en ISO ou `auto`. (source : test_engine_crispasr.py)
- `CSP-02` Aucun terme du glossaire n'est envoyé à CrispASR. Une réunion ajoute `diarize=true` et `diarize_method` de DIAR_METHOD, et chaque mot porte la personne de son segment. (source : test_engine_crispasr.py)
- `CSP-03` Le moteur est prêt seulement si `GET /health`, appelé sans clé, répond 200 avec `status` à `ok`. (source : test_engine_crispasr.py)
- `CSP-04` Une panne de connexion, un délai ou un 503 donne « indisponible », un 429 « saturé », tout autre statut une erreur qui ne cite que le code. Une réponse 200 illisible est une erreur du moteur, et une réponse sans parole donne un texte vide sans mot. (source : test_engine_crispasr.py)
- `CSP-05` Le délai de lecture vaut 600 s par morceau, et le plus grand de 600 s et de la durée de l'audio pour une réunion. (source : test_engine_crispasr.py)
- `CSP-06` Le fichier d'une réunion est lu depuis le disque pendant l'envoi et toujours refermé. Abandonner la transcription ferme la requête en cours avant sa réponse. (source : test_engine_crispasr.py)
- `CSP-07` L'avancement d'une réunion est estimé à quatre fois le temps écoulé (25 s donnent 100 s d'audio), plafonné à 95 % de la durée. (source : test_engine_crispasr.py)
- `CSP-08` En flux, l'audio est coupé en morceaux de 15 s au plus, avec une phrase finale par morceau aux instants du fichier. (source : test_engine_crispasr.py)

### Moteur de dictée en direct (LIV)

- `LIV-01` Chaque session lance `--stream --stream-json --vad -vm VAD -m MODELE -l LANGUE -t N --stream-step 1000 --stream-final-on-silence-ms 800`, suivi de LIVE_STREAM_ARGS. (source : test_engine_crispasr_stream.py)
- `LIV-02` L'audio est ramené à 16 kHz mono 16 bits par ffmpeg, quel que soit le débit du client. (source : test_engine_crispasr_stream.py)
- `LIV-03` Un mot ne sort qu'après deux textes partiels successifs qui s'accordent, sans tenir compte de la casse ni de la ponctuation, dans sa dernière forme, et n'est jamais retiré. (source : test_engine_crispasr_stream.py)
- `LIV-04` Tout delta est précédé d'une espace, sauf le premier depuis la dernière validation. Les deltas continuent sans répétition quand la fenêtre du moteur glisse, même si son premier mot est coupé. (source : test_engine_crispasr_stream.py)
- `LIV-05` Les textes finals attendent la validation du client, puis sortent dans l'ordre avant sa confirmation. (source : test_engine_crispasr_stream.py)
- `LIV-06` Une validation écrit 3 s de silence, et se clôt au `silence` du moteur daté d'au moins 1,8 s après elle. Une validation sans parole ne donne que la confirmation, et un même `silence` peut clore deux validations en répartissant les textes selon leur début. (source : test_engine_crispasr_stream.py)
- `LIV-07` Un vidage jette la prise de parole en cours et se confirme aussitôt, sans perdre le texte d'une validation encore ouverte. (source : test_engine_crispasr_stream.py)
- `LIV-08` Au-delà de LIVE_MAX_SESSIONS le moteur est saturé, et une session rend toujours sa place. (source : test_engine_crispasr_stream.py)
- `LIV-09` Un modèle, un modèle de voix, un binaire ou ffmpeg absent rend le moteur indisponible, sans citer de chemin ; CrispASR n'est pas lancé si un modèle manque. Un moteur qui s'arrête, ou qui écrit une ligne de plus de 64 Kio, rend la session indisponible. (source : test_engine_crispasr_stream.py)
- `LIV-10` L'envoi d'audio n'attend jamais le moteur ; au-delà de 120 s d'audio en attente il est refusé comme saturé, puis accepté de nouveau une fois la file résorbée, et les silences de validation ne sont jamais refusés. (source : test_engine_crispasr_stream.py)
- `LIV-11` `(interne)` Les deux processus sont tués et attendus à la fermeture, à l'annulation et sur une exception. (source : test_engine_crispasr_stream.py)

### Realtime (RT)

- `RT-01` La route est `/v1/realtime?intent=transcription`, et elle envoie d'abord `session.created` ; le SDK d'OpenAI fonctionne tel quel. (source : test_live.py)
- `RT-02` Une mauvaise clé reçoit un événement `error` `invalid_api_key`, puis la fermeture 1008. Sans `intent=transcription`, l'erreur est `unsupported_intent` ; avec un modèle de conversation, elle est `unsupported_model` ; les deux ferment en 1008. (source : test_live.py)
- `RT-03` Une erreur a la forme `{type: "error", event_id, error: {type, code, message, param, event_id}}`, où le second `event_id` reprend celui de l'événement du client. (source : test_live.py)
- `RT-04` `session.update` règle `audio.input.format`, `transcription` et `turn_detection`, et `session.updated` renvoie les réglages en vigueur. (source : test_live.py)
- `RT-05` Le format est `audio/pcm`, à un débit entier de 8000 à 96000 Hz, 24000 par défaut. La langue vient de `languages[0]`, sinon de `language`, et la session annonce null pour `auto`, `und` ou une absence. (source : test_live.py)
- `RT-06` Un réglage invalide donne `invalid_value` avec le chemin complet du champ en `param` (par exemple `session.audio.input.format.rate`), et la session reste inchangée. Un `prompt` non textuel ou trop grand donne `invalid_value`, param `session.audio.input.transcription.prompt`. (source : test_live.py)
- `RT-07` Le moteur reçoit le glossaire du compte, le `prompt`, puis les `keywords`, sans doublon. (source : test_live.py)
- `RT-08` `semantic_vad` donne toujours `unsupported_turn_detection`, param `session.audio.input.turn_detection`, et `server_vad` aussi si le moteur ne ferme pas seul les prises de parole. Avec un moteur qui l'accepte, `server_vad` prend 500 ms de silence par défaut. (source : test_live.py)
- `RT-09` L'audio arrive en base64 PCM 16 bits ; un nombre impair d'octets donne `invalid_value`, param `audio`, et n'est pas compté. (source : test_live.py)
- `RT-10` Un commit donne `input_audio_buffer.committed` `{item_id: "item_1", previous_item_id: null}`, chaînés ensuite. (source : test_live.py)
- `RT-11` Le texte final est un seul `conversation.item.input_audio_transcription.completed` `{item_id, content_index: 0, transcript, usage: {type: "duration", seconds: 1.4}}`, dont les textes finals sont joints par une espace et corrigés par le glossaire. Les deltas `conversation.item.input_audio_transcription.delta` portent déjà l'`item_id` du commit à venir. (source : test_live.py)
- `RT-12` Un commit sans audio donne `input_audio_buffer_commit_empty`, et la session continue. Changer les réglages après le début de l'audio donne `session_already_started`. (source : test_live.py)
- `RT-13` `input_audio_buffer.clear` est confirmé par `input_audio_buffer.cleared`. (source : test_live.py)
- `RT-14` Une panne du moteur envoie l'erreur `overloaded` ou `upstream_error`, puis ferme en 1011. Une session sans événement du client finit par `idle_timeout`, et une session au-delà de sa limite d'audio par `audio_too_long`, toutes deux fermées en 1000. (source : test_live.py)
- `RT-15` La session du moteur ne s'ouvre qu'au premier audio, et se rouvre à chaque prise de parole si le moteur n'accepte qu'un commit. (source : test_live.py)

### Voix (TTS)

- `TTS-01` POST /v1/audio/speech rend du mp3 par défaut. (source : test_speech.py)
- `TTS-02` Les types de contenu sont mp3 `audio/mpeg`, opus `audio/ogg`, aac `audio/aac`, flac `audio/flac`, wav `audio/wav` et pcm `audio/pcm`, ce dernier en 24 kHz mono 16 bits sans en-tête. Un format inconnu, vide ou dans une autre casse donne 400, param `response_format`, code null. (source : test_speech.py, test_audio.py)
- `TTS-03` `speed` va de 0.25 à 4 inclus ; une chaîne, un booléen, NaN, Infinity ou une valeur hors bornes donne 400 « speed must be a number between 0.25 and 4. », param `speed`. La vitesse change la durée sans passer par le moteur de voix, qui ne la reçoit pas. † (source : test_speech.py, test_audio.py, test_engine_openai_tts.py)
- `TTS-04` `input` absent donne 400 `missing_required_parameter`, non textuel `invalid_type`, blanc `empty_string`, tous avec param `input`. `input` sans lettre ni chiffre, ou avec un substitut Unicode isolé, donne 400 `invalid_value`, param `input`. `input` de 4096 caractères est accepté, et au-delà donne 400 `string_above_max_length`. † (source : test_speech.py)
- `TTS-05` Les champs se valident dans l'ordre `input`, `response_format`, `speed`, et la première erreur est rendue. (source : test_speech.py)
- `TTS-06` Un corps illisible, en UTF-8 invalide, trop imbriqué ou qui n'est pas un objet donne 400, param null. Un corps de plus de 1 Mio donne 413 `payload_too_large`. (source : test_speech.py)
- `TTS-07` La synthèse est toujours en français, et les autres champs sont ignorés. (source : test_speech.py)
- `TTS-08` La voix demandée est reconnue sans la casse et part dans l'écriture du moteur ; inconnue, absente ou non textuelle, elle cède à celle du compte, puis à DEFAULT_VOICE. Une voix de compte ou par défaut que le moteur ignore laisse l'avertissement « voice unknown to engine name=X » ou « default voice unknown to engine name=X ». (source : test_speech.py)
- `TTS-09` La liste des voix est lue une fois puis gardée, sauf si la lecture échoue. (source : test_speech.py)
- `TTS-10` Le texte se coupe après `.`, `!`, `?`, `…` et à chaque retour à la ligne, sans couper `3.14` ni `example.org`, et l'espace insécable et le guillemet fermant restent avec leur phrase. Une phrase de plus de 300 caractères se recoupe aux virgules, puis aux espaces, puis au caractère ; un morceau sans lettre ni chiffre rejoint le précédent, ou le suivant s'il est en tête. (source : test_speech.py)
- `TTS-11` Le son de la première phrase part avant la synthèse de la suivante. (source : test_speech.py)
- `TTS-12` Une panne avant le premier son donne 429, 502 ou 500 ; après, le flux est coupé avec le statut 200 et le journal note « speech stream cut class=… ». (source : test_speech.py)
- `TTS-13` Un client qui part arrête ffmpeg et la synthèse en cours, et la requête est journalisée 499. (source : test_speech.py)
- `TTS-14` Le serveur de voix reçoit `{"model":"tts-1","input","voice","response_format":"pcm"}`, sans clé, et sa liste vient du champ `voices` de `GET /v1/audio/voices`. (source : test_engine_openai_tts.py)
- `TTS-15` Au plus TTS_MAX_CONCURRENT synthèses partent ensemble, et un 429 est réessayé avant de devenir « saturé ». Une panne de connexion ou un 503 du serveur de voix le rend indisponible, et un autre statut donne une erreur qui ne cite que le code. (source : test_engine_openai_tts.py)
- `TTS-16` `(interne)` Le découpage reste linéaire sur une longue suite de signes. La chaîne ffmpeg enchaîne deux étages hors de 0,5 à 2 (`atempo=2.0,atempo=1.5` pour 3). (source : test_speech.py, test_audio.py)

### Page web et OIDC (WEB)

- `WEB-01` GET / sans session redirige en 302 vers /login. (source : test_web.py)
- `WEB-02` /login redirige en 302 vers le fournisseur d'identité avec le scope `openid email profile`, PKCE S256 et `redirect_uri` `{PUBLIC_URL}/auth/callback`, barres finales de PUBLIC_URL tolérées. Un fournisseur d'identité injoignable donne une page HTML 502 et le journal « login unavailable class=… ». (source : test_web.py)
- `WEB-03` Un retour réussi crée ou met à jour le compte, ouvre une session neuve avec un nouveau jeton CSRF, et redirige en 303 vers /. (source : test_web.py)
- `WEB-04` `userinfo` n'est appelé que si le jeton n'a pas de `sub` ou d'email, et son `sub` doit être celui du jeton ; sinon la réponse est 400. Une erreur OAuth ou un état invalide donne 400 avec un lien vers /login, sans poser de cookie, et ne journalise que la classe. (source : test_web.py)
- `WEB-05` Un email déjà pris par un autre `sub` donne 409 « Un autre compte utilise déjà cet email. Adressez-vous à l'administrateur. ». † (source : test_web.py)
- `WEB-06` Le cookie `session` est signé et porte `Secure`, `HttpOnly` et `SameSite=Lax`. Une session dont le compte a disparu, ou dont le `sub` manque ou diffère, est vidée : 302 sur la page, 403 sur un POST, 401 sur l'aperçu. (source : test_web.py)
- `WEB-07` Les pages HTML portent la CSP `default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; font-src 'self'; media-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'` et `Cache-Control: no-store`. (source : test_web.py)
- `WEB-08` La page montre les blocs Clés, Glossaire, Consignes de reformulation et Voix et l'adresse `{PUBLIC_URL}/v1`, échappe les valeurs et n'a ni script ni ressource externe. La page affiche « Modifications enregistrées » avec `?saved=1`, et reste servie, voix « indisponible » et sans lecteur audio, quand le moteur de voix est en panne. (source : test_web.py)
- `WEB-09` L'apparence suit Stack UI, avec des palettes claire et sombre d'un contraste d'au moins 4,5. (source : test_web.py)
- `WEB-10` /icon.svg, /apple-touch-icon.png (180 × 180) et /fonts/Figtree-Variable.ttf (`font/ttf`) se servent sans session, avec un `max-age`. (source : test_web.py)
- `WEB-11` POST /keys, /keys/{id}/revoke, /keys/{id}/delete, /settings, /settings/reset-instructions et /logout exigent une session et le jeton CSRF, sinon 403. Sans session, le corps d'un POST n'est pas lu. (source : test_web.py)
- `WEB-12` Un formulaire de plus de 256 Kio donne 413, annoncé ou découvert à la lecture ; un formulaire de la taille exacte est lu, et un multipart sans boundary donne 400. (source : test_web.py)
- `WEB-13` Un libellé de clé compte de 1 à 100 caractères après retrait des espaces, sinon 400, et la clé n'apparaît en clair que dans la réponse à sa création. Révoquer une clé redirige en 303 vers `/?saved=1` et la montre « révoquée le … » ; une clé inconnue, d'un autre compte ou d'un numéro démesuré donne 404. (source : test_web.py)
- `WEB-14` /settings n'enregistre que les champs reçus, en LF et sans espace de bord, range vides les consignes par défaut et écrit la voix comme le moteur. (source : test_web.py)
- `WEB-15` Un champ refusé (plus de 20 000 caractères, plus de 500 lignes, voix inconnue ou vide) donne 400 et n'enregistre rien ; aucun champ connu donne 400 « Aucune modification… ». Changer de voix pendant une panne du moteur de voix donne 502 et n'enregistre rien. (source : test_web.py)
- `WEB-16` /logout vide la session et rend 200 « Vous êtes déconnecté de dictee. ». Une copie du cookie de cette session est ensuite refusée. † (source : test_web.py)
- `WEB-17` GET /voice/preview?voice= rend un mp3 `audio/mpeg`, synthétisé une fois par voix même pour des requêtes simultanées, sans garder les échecs. L'aperçu donne 401 sans session, 400 pour une voix inconnue, et 429 ou 502 sur une panne du moteur. (source : test_web.py)
- `WEB-18` Une seule plage `Range` donne 206 avec `Content-Range`, coupée à la taille, suffixe compris et malgré les espaces et la casse ; une plage après la fin donne 416 `bytes */taille`. Une plage multiple, inversée, mal formée ou d'une autre unité est ignorée et donne 200 avec le fichier entier. (source : test_web.py)
- `WEB-19` `(interne)` L'en-tête `Range` se lit en temps linéaire. (source : test_web.py)
- `WEB-20` POST /keys/{id}/delete efface une clé révoquée du compte et redirige en 303 vers `/?saved=1`. Une clé encore valable, inconnue ou d'un autre compte donne 404 et reste en place. Ce comportement est postérieur à la version Python. (source : web_routes_tests.blood)

### Journaux (LOG)

- `LOG-01` Chaque requête de transcription écrit une seule ligne `user=… route=transcriptions model=… mode=… audio_s=… engine_ms=… llm_ms=… decision=… mismatch=… status=… task=…`, avec `-` pour l'inconnu et `audio_s` à une décimale. (source : test_lifecycle.py, test_transcriptions.py)
- `LOG-02` `user` vaut le numéro du compte, `default` sans compte et `-` avant l'identification. Pour une tâche, `engine_ms`, `llm_ms` et `decision` valent `-` sur la ligne de la requête, qui finit par l'identifiant servi. (source : test_transcriptions.py, test_speech.py)
- `LOG-03` La fin d'une tâche écrit une ligne `task=… user=… mode=… audio_s=3.0 chunks=… starts=1 retries=0 engine_ms=… llm_ms=… status=… error=…`, où `chunks` vaut `-` pour une réunion. (source : test_runner.py)
- `LOG-04` La voix écrit `user=… route=speech model=… chars=19 sentences=2 voice=Lucien format=wav first_ms=… engine_ms=… status=200`. (source : test_speech.py)
- `LOG-05` Le Realtime écrit `route=realtime user=default audio_s=0.5 turns=0 status=closed`, où le statut vaut aussi `idle`, `limit`, `overloaded`, `upstream_error` ou `server_error`. (source : test_live.py)
- `LOG-06` Une valeur du client garde ses lettres, chiffres et `_.:/-`, le reste devient `?`, sur 64 caractères au plus, et une valeur vide `-`. (source : test_lifecycle.py)
- `LOG-07` `mismatch` compte les phrases finales qui contredisent le texte déjà relayé, et vaut `-` quand rien n'est relayé. (source : test_transcriptions.py)
- `LOG-08` Une exception imprévue ne laisse que « unexpected error class=… ». Un arrêt anormal de la dictée en direct laisse « live transcription read stopped error=ValueError » ou « live transcription write stopped error=ValueError ». (source : test_errors.py, test_app.py, test_engine_crispasr_stream.py)
- `LOG-09` Une connexion réussie ne journalise que « login user=N ». Aucun journal ne contient de texte, de glossaire, de `prompt`, d'email, de clé ni de message d'exception. (source : test_web.py, test_transcriptions.py, test_speech.py, test_live.py, test_runner.py)
- `LOG-10` `(interne)` Une requête sans statut fixé est journalisée 500, et la ligne ne s'écrit jamais deux fois. Les journaux `httpx` et `httpx2` sont réduits aux avertissements. (source : test_lifecycle.py, test_main.py)

### Arrêt et démarrage (RUN)

- `RUN-01` L'arrêt laisse 20 s aux requêtes en cours. (source : test_main.py)
- `RUN-02` Le démarrage ouvre la base, crée le dossier des tâches et reprend les tâches non finies. L'arrêt de l'app arrête le lanceur de tâches sans finir ni perdre celles en cours. (source : test_app.py, test_runner.py)
- `RUN-03` `(interne)` Un client HTTP fourni n'est pas fermé à l'arrêt, celui de l'app l'est. Chaque module s'importe seul, sans cycle. (source : test_app.py, test_imports.py)

### Relais s2s/gate (GAT)

- `GAT-01` Sans `Authorization` exactement égal à `Bearer <clé>`, toute requête, HEAD et OPTIONS compris, reçoit 401 avec un corps vide, avant tout contact avec le service. À la différence de dictee, le relais refuse `bearer` en minuscules, et deux en-têtes `Authorization` dont le premier est faux donnent 401. (source : s2s/gate/tests/test_gate.py)
- `GAT-02` Sans CONVERSATION_GATE_KEY, ou avec une valeur vide, le processus sort en erreur et nomme la variable sur la sortie d'erreur. (source : s2s/gate/tests/test_gate.py)
- `GAT-03` Une requête autorisée qui n'est pas une ouverture WebSocket reçoit 404, sauf celle de `GAT-11`, et une cible qui ne commence pas par `/` reçoit 400. (source : s2s/gate/tests/test_gate.py)
- `GAT-04` Le chemin et la query string sont transmis octet pour octet (`x=a%20b` reste encodé). Les trames texte et binaires passent dans les deux sens, inchangées et dans l'ordre, trame vide et trame de 5 Mio comprises. (source : s2s/gate/tests/test_gate.py)
- `GAT-05` L'événement client `input_audio_buffer.clear` est remplacé par deux trames `input_audio_buffer.append` d'une seconde de silence (48 000 octets nuls chacune), avant la trame suivante. Seul un objet JSON dont `type` a cette valeur est remplacé, espaces et autres champs tolérés ; la même chaîne ailleurs, du texte non JSON ou un JSON trop imbriqué passe tel quel. (source : s2s/gate/tests/test_gate.py)
- `GAT-06` Un `clear` venu du service passe au client sans changement. (source : s2s/gate/tests/test_gate.py)
- `GAT-07` Un service injoignable ferme le client avec le code 1011. Le code de fermeture de chaque côté est transmis à l'autre (4001, 4002) ; une coupure du service sans code donne 1011. (source : s2s/gate/tests/test_gate.py)
- `GAT-08` Une connexion muette reste ouverte. (source : s2s/gate/tests/test_gate.py)
- `GAT-09` Le journal écrit une ligne `open` et une ligne `close` avec `replaced_clear=N`, sans clé, chemin ni contenu de trame. (source : s2s/gate/tests/test_gate.py)
- `GAT-10` `(interne)` La connexion au service a 10 s de délai, sans délai total ni de lecture, et un client qui ferme sans code donne 1000. (source : s2s/gate/tests/test_gate.py)
- `GAT-11` `POST /v1/realtime/calls` avec la clé répond 200 `application/sdp` à l'offre SDP du champ `sdp` d'un formulaire : chaque section `m=` revient sur le port 9 avec un candidat sur 127.0.0.1, des valeurs ICE et une empreinte tirées au sort. Une offre absente, illisible ou sans section donne 400, un corps de plus de 1 Mio 413, et le service n'est jamais contacté. Le journal écrit seulement qu'une offre a été répondue. (source : s2s/gate/tests/test_gate.py)

### Outils integration et s2s (OUT)

- `OUT-01` `compat_test.py` envoie un `session.update` identique à celui du bridge d'Open WebUI : session `realtime`, sortie audio, PCM 24 kHz, `server_vad` sans réponse ni interruption automatiques, outils `generate_chat_completion` et `play_animation`. Il reproduit aussi les réponses hors conversation (`conversation: "none"`), les résultats d'outils et les instantanés `chat_context_N`, dont chacun efface le précédent. (source : s2s/tests/test_compat.py)
- `OUT-02` Un ajout d'audio vide, d'un nombre impair d'octets ou de plus de 48 000 octets lève `ValueError`, et un découpage hors de 20 à 100 ms aussi. Le silence final d'un audio est retiré par blocs de 20 ms, au seuil d'amplitude 500 inclus. (source : s2s/tests/test_compat.py)
- `OUT-03` Un texte final null, absent ou blanc ne compte pas comme une transcription finie. (source : s2s/tests/test_compat.py)
- `OUT-04` `--points 2,7` choisit les contrôles parmi 10, `--points` seul lève `ValueError`, et `--skip-gate` affiche `SKIP 1` et dispense de la clé du relais. Sans `--skip-gate`, l'absence de CONVERSATION_GATE_KEY donne le code de sortie 1 et nomme la variable. (source : s2s/tests/test_compat.py)
- `OUT-05` `probe_litellm.py` lit la fréquence, les canaux, les bits et la taille d'un WAV, bornée aux octets présents, et refuse un WAV tronqué, sans `fmt`, sans `data` ou de fréquence nulle. (source : s2s/tests/test_probe.py)
- `OUT-06` `run.py` joue 18 contrôles, s'arrête au premier échec, sort avec 1 dans ce cas et 0 sinon ; `--only` ajoute les contrôles dont dépendent ceux demandés. (source : integration/run.py)
- `OUT-07` `run.py` exige que la dictée retrouve au moins 60 % des mots, et que la langue rendue soit `und` sans langue et `fr` avec `language=fr`. (source : integration/run.py)
- `OUT-08` `run.py` exige que trois formats d'une même réunion servent une seule tâche, avec `mode=diarize`, `chunks=-` et les personnes A et B. (source : integration/run.py)
- `OUT-09` `run.py` exige au moins deux deltas pour un audio de plus de 30 s, et que leur concaténation égale `done`, au caractère près pour le flux de 11 minutes. (source : integration/run.py)
- `OUT-10` `run.py` exige que `dictee-clean` rende le texte brut avec 200 quand la passerelle est injoignable. (source : integration/run.py)
- `OUT-11` `run.py` exige les signatures de fichier de mp3, opus, aac et flac, et un pcm deux fois plus court à la vitesse 2, à 10 % près. `run.py` exige qu'une tâche en arrière-plan finisse à `progress` 1, expire exactement après la rétention et efface son dossier. (source : integration/run.py)
- `OUT-12` `run.py` exige qu'une requête coupée soit journalisée 499, que sa tâche continue, et que le même fichier renvoyé la rejoigne. `run.py` exige qu'un flux coupé au premier delta arrête le travail du moteur, et qu'une transcription courte passe pendant une longue. (source : integration/run.py)
- `OUT-13` `run.py` exige 429 `long_audio_busy` pour la tâche longue de trop, avec une tâche `in_progress` et les autres `queued`. (source : integration/run.py)
- `OUT-14` `run.py` exige qu'une tâche longue reprenne après un redémarrage sans recul d'avancement et finisse avec `starts=2`. (source : integration/run.py)
- `OUT-15` `run.py` exige `input_audio_buffer.cleared` en 5 s au plus après `clear`, et le texte final en 60 s au plus. `run.py` exige que la mémoire de CrispASR reste sous 3 Gio pendant la concurrence. (source : integration/run.py)
- `OUT-16` `check_crispasr.py` exige de CrispASR seul `/health` à `ok`, des mots horodatés en ordre, une personne par segment et `/progress` de 0 à 100 au travail, à -1 au repos. `live_words.py` affiche des lignes `clé=valeur` sans texte transcrit, et sort avec 0 si le direct rend au moins 95 % du nombre de mots de la passe hors direct, 1 sinon, 2 sur une commande en échec. (source : integration/check_crispasr.py, integration/live_words.py)

### Cas délicats pour le portage

1. **Arrondi des nombres.** `round` de Python arrondit au pair le plus proche sur la valeur binaire exacte : les 3 décimales du JSON et les millisecondes de SRT et VTT, calculées séparément, doivent suivre cette règle et non l'arrondi au supérieur.
2. **Forme des flottants en JSON.** Un flottant entier s'écrit `0.0` et `7200.0`, alors que `seek` et `created` s'écrivent `0` ; beaucoup de langages écrivent `0` dans les deux cas.
3. **Espacement du JSON.** Les événements SSE ont une espace après `:` et `,`, alors que les réponses HTTP sont compactes ; les deux laissent les accents et `<`, `>`, `&` non échappés.
4. **Ordre des clés.** Les objets sortent dans l'ordre de construction (`type` en premier dans un segment de locuteur), et une table non ordonnée le perdrait.
5. **Empreinte des réglages.** Elle porte sur un JSON compact, à clés triées et en ASCII échappé (`\u00e9`) : une autre forme empêcherait de rejoindre les tâches déjà en base.
6. **Longueurs en points de code.** Les limites de 84, 300, 4096 et 20 000 caractères et le rapport de reformulation comptent des points de code, ni des octets ni des unités UTF-16.
7. **Substitut Unicode isolé.** `\ud800` est accepté par le lecteur JSON de Python, puis refusé en 400 `invalid_value` ; un lecteur strict rendrait plutôt l'erreur de JSON illisible, avec param null.
8. **Espaces Unicode.** `split` et `strip` traitent U+00A0 et U+202F comme des espaces, et `splitlines` coupe aussi sur U+2028, U+0085 et `\v` : le compte des mots, des lignes et des phrases en dépend.
9. **Classes de caractères.** `\w`, `\d` et `isalnum` couvrent tout Unicode en Python, alors que beaucoup de moteurs se limitent à l'ASCII ; le glossaire, les journaux et `Range` s'en servent, mais le code de langue n'accepte que `[A-Za-z]`.
10. **Casse sans accents perdus.** Les voix et le glossaire se comparent par `casefold`, plus large que la mise en minuscules (`ß` égale `ss`), et la recherche du glossaire combine `casefold` et une expression sans casse.
11. **Expressions régulières.** Les motifs utilisent des assertions arrière, absentes de RE2 et de ses dérivés, et les tests exigent un temps linéaire sur de très longues suites.
12. **Typage des nombres JSON.** `speed` refuse les booléens et accepte un entier, NaN et Infinity sont lus puis refusés en 400 param `speed`, et `rate` refuse `24000.0`.
13. **Fins de texte.** Le SRT finit par un seul `\n`, une transcription vide donne zéro octet, et le VTT vide vaut `WEBVTT\n\n`.
14. **Bornes strictes ou incluses.** Un audio est long si sa durée dépasse le seuil, une tâche expire dès l'égalité, les coupes à 20 et 40 s et les sous-titres de 7 s et 84 caractères sont acceptés ; la durée d'un morceau se mesure par `fin - début`, pour éviter un arrondi.
15. **Égalités et ordre des silences.** À distance égale de la cible, la coupe la plus tôt l'emporte, ce qui demande un tri préalable et un minimum stable.
16. **Dates.** Les tâches portent des secondes Unix entières tronquées, et les comptes des chaînes ISO 8601 UTC ; `expires_at` tronque la somme, pas ses termes.
17. **Statut différé d'un flux.** Le statut part après le premier texte ou la fin du moteur : une panne plus tôt est une réponse JSON 429 ou 502, une panne plus tard un événement `error` sous 200.
18. **Client qui raccroche.** Le statut 499 n'existe que dans le journal ; une tâche continue, un flux ou une voix s'arrête, et le nettoyage ne doit être annulé qu'une fois, même avant le premier octet.
19. **Réservation d'une place longue.** Elle se prend pendant le décodage, sans attente entre le test et l'incrément, et se rend sur tous les chemins de sortie ; la file doit rester dans l'ordre d'arrivée.
20. **Une seule ligne de journal.** La ligne d'un flux s'écrit à la fin du flux et non au retour de la route, et une seule fois même si plusieurs chemins de fin se croisent.
21. **Processus ffmpeg et CrispASR.** Il faut les tuer, vider leurs tubes et attendre leur fin sur tous les chemins, et fermer dans le parent les deux bouts du tube qui les relie, sinon la fin de l'entrée n'arrive jamais.
22. **Dictée en direct.** Les temps se comptent sur les octets rangés et non sur l'horloge, l'envoi n'attend jamais le moteur, et `clear`, `commit` et les textes en retard se départagent par le début de chaque prise de parole.
23. **En-têtes.** Les noms sont insensibles à la casse, le schéma `Bearer` l'est pour dictee mais pas pour le relais, et `text/vtt; charset=utf-8` ou `Content-Range` doivent sortir à l'identique ; `audio/mpeg` n'a pas de charset.
24. **Multipart et formulaires.** Les champs se valident à l'arrivée du fichier puis à la fin, le premier exemplaire d'un champ l'emporte, l'UTF-8 invalide est remplacé et non refusé, et `Content-Length` ne suffit pas à borner la lecture.
25. **État existant.** Un portage sans perte doit relire la base (`user_version` 2, clés en SHA-256, tâches anciennes) et le format du cookie signé, sinon chacun doit se reconnecter et les tâches en cours sont perdues.

## 9. Mise en service

La nuit se termine par une PR de `blood/integration` vers `main`, et le mainteneur fusionne lui-même. Le tag `pre-blood` est posé sur `main` et poussé avant l'ouverture de la PR.

La PR n'est ouverte comme prête que si tout ce qui suit est prouvé sur un clone neuf de `blood/integration` :

1. `blood check`, `blood lint`, `blood test` et `blood build` réussissent.
2. Tous les comportements obligatoires passent, et les seuls écarts sont ceux de la section 2.
3. Les images se construisent, dictee et le relais démarrent, et leur parcours principal fonctionne.
4. `git ls-files` ne montre aucun code non Blood hors de la section 7.
5. Les dépendances suivent la section 6, et il ne reste ni `TODO` ni fonction factice.

Sinon, `blood/integration` reste poussée dans son meilleur état, sans PR ni tag.

**Essai avec les vrais modèles.** Il tourne dans un clone à part qui est effacé ensuite, avec un fichier d'environnement hors du dépôt qui porte `HF_TOKEN`, `PTTS_MODEL` et `CRISPASR_VERSION`. Le contenu de ce fichier n'est jamais affiché. Tout ce que l'essai crée est retiré à la fin.

**Avant de redéployer.** Le contrôle de santé de dictee devient `["CMD", "dictee", "healthcheck"]` sur la plateforme de déploiement, et celui du relais `["CMD", "gate", "healthcheck"]` s'il en a un.
