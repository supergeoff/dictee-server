# Moteur de transcription intégré : blood-stt remplace CrispASR, `dictee-clean` disparaît

- **Date** : 1er janvier 2027
- **Statut** : design validé le 1er janvier 2027
- **Spec de référence touchée** : `2026-10-31-dictee-server-design.md`, mise à jour à la fin du chantier (sections 1, 3 à 8)
- **Plan** : `../plans/2027-01-01-moteur-blood.md`

## Intention

La transcription passe aujourd'hui par CrispASR, qui tourne comme un serveur HTTP pour les fichiers et comme un processus par session pour la dictée en direct. blood-stt est une bibliothèque de transcription écrite en Blood, le langage de dictee. L'intégrer supprime un service, une image et deux protocoles, et elle est plus rapide sur un processeur. dictee devient ainsi le seul programme à faire tourner pour transcrire, à côté de Phonon qui garde la voix.

La reformulation par LLM (`dictee-clean`) n'est plus utilisée. Elle sort dans le même chantier, et dictee n'a alors plus besoin de la passerelle LiteLLM.

![Les flux après le chantier](2027-01-01-moteur-blood-schema.webp)

## Décisions de l'utilisateur

- Dictée en fin de phrase (fichier envoyé d'un coup) : **Cohere Transcribe 2 Nano**.
- Réunion avec locuteurs : **Cohere Transcribe 2 Nano** et **Nemotron 3 Diarization**.
- Dictée en direct : **TinyASR**.
- `dictee-clean` est retiré.
- Phonon reste le moteur de voix.

## Buts

- Les routes, les formats et les événements de l'API ne changent pas, sauf le retrait de `dictee-clean`.
- Un seul processus transcrit. Les modèles sont chargés au démarrage et partagés entre les requêtes.
- Une dictée courte aboutit pendant qu'une réunion se transcrit.
- Chaque modèle se remplace par des valeurs du `.env` tant qu'il est de la même famille, et par un nouvel adaptateur sinon.
- CrispASR sort du dépôt : service, image, modèles, adaptateurs, outils et documentation.

## Non-buts

- La réécriture de speech-to-speech en Blood. C'est un chantier suivant, avec sa propre spec. Ici, seule l'adresse de sa transcription change.
- La détection automatique de la langue en direct.
- Un second moteur de transcription gardé en parallèle. Le retour arrière passe par git (voir « Mise en service »).
- Une accélération par carte graphique.

## Mesures qui fondent les choix

Elles datent du 1er janvier 2027 et viennent d'une machine de test (Xeon à 2,3 GHz, 4 cœurs, 4 fils), **pas du serveur de production**. La précision porte sur 40 extraits français de FLEURS, soit 985 mots lus à voix haute.

| Modèle et moteur | Mots faux | Durée des 40 extraits (393 s) | Mémoire |
|---|---|---|---|
| CrispASR, Fluid Speech Pro (actuel) | 3,2 % | 86 s | 1,0 Go |
| blood-stt, Cohere Nano | 3,9 % | 20 s en AVX-512, 42 s en AVX2 | 0,8 Go |
| blood-stt, TinyASR français | 5,8 % | 6 s en AVX-512, 8 s en AVX2 | 0,1 Go |

| Usage avec blood-stt | Durée | Mémoire |
|---|---|---|
| Réunion de 2 min 26 avec locuteurs | 8 s, contre 38 s avec CrispASR | 0,8 Go, contre 3,0 Go |
| Réunion de 33 min avec locuteurs | 91 s | 0,9 Go |
| Réunion de 1 h 58 avec locuteurs, machine partagée avec d'autres essais | 386 s | 1,2 Go |
| Direct : premier mot affiché | 1,8 s après le début | 0,1 Go |
| Direct : texte final après la fin de la parole | 0,2 s | |

Les réunions d'essai sont des extraits lus mis bout à bout. Elles ne disent donc rien de la séparation des voix dans une vraie conversation, où les gens se coupent la parole.

Un prototype jetable a vérifié l'intégration elle-même, avec la bibliothèque appelée depuis un programme Blood 0.0.28 compilé en AVX2 :

| Question | Résultat |
|---|---|
| La dépendance git épinglée se résout et se compile | Oui. |
| Précision du chemin d'appel retenu | 3,6 % de mots faux (35 sur 985). |
| Deux transcriptions simultanées sur un seul modèle, sans verrou | Oui. |
| Dictée de 14 s, seule puis pendant une réunion | 1,6 s, puis 3,4 s. |
| Annuler une réunion en cours | Le calcul s'arrête en 0,9 s. |
| Deux dictées en direct simultanées, chacune validée au milieu | Oui, avec 0,8 cœur par session et 101 Mo en tout. |

## Ce qui change pour l'utilisateur

- **Précision.** Cohere Nano fait un peu plus d'erreurs que Fluid Speech Pro sur ces extraits (3,6 à 3,9 % contre 3,2 %). En direct, TinyASR en fait davantage (5,8 %).
- **Nombres.** Cohere Nano écrit souvent les nombres en lettres (« soixante-dix points »), là où Fluid Speech Pro écrit « 70 ».
- **Direct.** Le texte du direct dépend un peu de la charge de la machine : deux sessions identiques menées ensemble ont rendu quelques mots différents.
- **Instants des mots.** Cohere ne dit pas quand chaque mot est prononcé (voir « Instants des mots »).
- **Consignes de reformulation.** Leur carte disparaît de la page de configuration.

## Approches considérées

| Approche | Arbitrage |
|---|---|
| **Retenue : la bibliothèque `ears` dans dictee** | Aucun service ni protocole en plus, modèles partagés, annulation entre deux morceaux. Une panne du moteur arrête tout dictee, et une montée de version de blood-stt se fait dans le code. |
| Le programme `blood-stt` lancé par requête | Une panne reste isolée. Chaque dictée recharge 335 Mo de modèle, et il faut lire la sortie texte d'un programme. |
| Un service HTTP séparé autour de `ears` | Une panne reste isolée et les modèles restent chargés. Il faut écrire et exploiter un serveur de plus, ce que le chantier veut supprimer. |

La première approche est la plus simple et le prototype en a levé les inconnues. Le risque de panne est limité, car les tâches vivent en base et reprennent au redémarrage.

## Conception

### Dépendance

`dictee/package.blood` reçoit le paquet `ears` par une source git épinglée au commit `2fb772b29bbe92bda003717d8d09748d4e8bf197` de `forktheseguys/blood-stt`, sous-dossier `pkg/ears`, avec les droits `.Clock`, `.Fs` et `.Scheduler`. Ce dépôt est public, donc la construction de l'image n'a besoin d'aucun jeton. Le projet n'a que quelques jours : le commit ne change que par une décision, jamais seul. Le paquet `ears_metal` n'est pas pris, car il ne sert que sur macOS, et `ears.card.Cards.No` dit à la bibliothèque de calculer sur le processeur.

### Modèles chargés

Au démarrage, avant d'écouter, dictee ouvre les fichiers de `MODEL_DIR` (`/models/current` par défaut) :

| Fichier | Modèle | Taille |
|---|---|---|
| `asr.gguf` | Cohere Transcribe 2 Nano, Q4_K_M | 335 Mo |
| `diar.gguf` | Nemotron 3 Diarization, q8_0 | 107 Mo |
| `vad.onnx.gz` | silero | 2 Mo |
| `live-fr.tzf.gz` | TinyASR, français et allemand | 32 Mo |
| `live-en.tzf.gz` | TinyASR, anglais, espagnol, italien et portugais | 32 Mo |

Un fichier absent ou refusé arrête dictee avec `startup error: <fichier> : <raison>`. Un fichier GGUF qui n'est pas un Cohere Transcribe est refusé de la même façon.

Le service `dictee-models` télécharge ces fichiers avant le démarrage de dictee. Il utilise l'image de dictee avec la commande `dictee pull-models`, qui reprend le code de `crispasr/src/pull.blood` : empreinte SHA-256 vérifiée, écriture sous un nom provisoire, aucun téléchargement si le fichier est déjà conforme. Chaque fichier a son couple de variables : `ASR_MODEL_URL` et `ASR_MODEL_SHA256`, puis de même avec `DIAR_MODEL`, `VAD_MODEL`, `LIVE_FR_MODEL` et `LIVE_EN_MODEL`. Le volume est neuf (`dictee-models`), monté en lecture seule dans dictee.

### Transcription d'un fichier

L'adaptateur `BloodFile` remplit le rôle `FileTranscriber` sans changer sa signature. Pour un morceau, il convertit le WAV 16 kHz en échantillons, cherche les passages parlés avec silero, coupe aux pauses, et fait écrire chaque partie par Cohere. Il teste l'annulation entre deux parties. Un morceau sans voix rend un texte vide sans appeler Cohere, qui invente des mots dans le bruit.

La langue est donnée à chaque appel, et le modèle la devine quand elle est `auto`. dictee continue d'annoncer `und` dans ce cas, puisque Cohere ne dit pas ce qu'il a entendu.

Pour une réunion, Nemotron écoute d'abord tout le fichier par tranches de 30 s, puis chaque tour de parole est découpé et écrit comme un morceau. Le résultat est une suite de mots portant leur locuteur, donc `label_speakers`, `build_segments` et les formats restent tels quels.

`ready()` rend toujours vrai, puisque les modèles sont chargés avant l'écoute. `speakers_progress` estime l'avancement à partir du temps écoulé depuis le vrai départ de la réunion, avec une vitesse relevée sur le serveur ; une réunion qui attend son tour reste à 0.

### Instants des mots

Cohere donne le texte d'une partie d'environ 30 s au plus, dont le début et la fin sont connus. L'adaptateur répartit ses mots sur les seuls passages parlés de cette partie, au prorata de leur longueur. Ainsi, `timestamp_granularities[]=word`, SRT et VTT continuent de répondre, avec des instants **approchés** : exacts au début et à la fin de chaque partie, estimés entre les deux. Le début et la fin d'un tour de parole viennent de Nemotron et ne sont pas estimés. Le README le dit.

L'alternative serait de refuser la granularité `word`. Elle casserait SRT et VTT, qui se construisent à partir des mots, pour un besoin où l'approximation suffit.

### Dictée en direct

L'adaptateur `BloodLive` remplit le rôle `LiveTranscriber` sans changer sa signature. Il garde `server_vad` à faux et `many_commits` à vrai.

| Message reçu | Effet |
|---|---|
| `Audio` | Le son est ramené à 16 kHz, puis donné à TinyASR par `ears.voice.Voice`, le chemin mesuré plus haut. Les mots devenus stables partent en `Partial`, chacun une seule fois. |
| `Commit` | La prise de parole se termine : le reste du son est écrit, `Final` puis `Committed` partent, et une nouvelle prise commence. |
| `Clear` | La prise en cours est jetée, puis `Cleared` part. |
| Fin de l'entrée | La session s'arrête sans rien émettre. |

Le rééchantillonnage se fait dans dictee, par un filtre passe-bas fenêtré qui garde son état d'un envoi au suivant. ffmpeg ne convient plus ici : c'est un processus à part, qui ne dit pas quand le son envoyé avant une validation est entièrement ressorti. L'adaptateur a besoin de ce moment exact pour clore une prise de parole sans perdre ni mélanger de mots. Les fichiers continuent de passer par ffmpeg.

TinyASR n'a pas le français et l'anglais dans le même fichier. L'adaptateur prend le premier fichier qui connaît la langue demandée, dans l'ordre du tableau des modèles, et le français quand aucune langue n'est donnée. Une langue qu'aucun fichier ne connaît rend l'erreur `Failed` du moteur.

Les limites actuelles restent : `LIVE_MAX_SESSIONS` sessions au plus (2 par défaut), puis `Overloaded`. L'adaptateur rend aussi `Overloaded` et ignore le son reçu quand plus de 120 s d'audio attendent leur calcul.

### Partage du processeur

`STT_THREADS` (4 par défaut) borne les fils d'un même calcul. Une réunion en prend la moitié, arrondie à l'unité supérieure, pour qu'une dictée courte garde de la place. `LIVE_THREADS` disparaît.

Le moteur étant dans dictee, un excès de mémoire arrêterait tout. Deux limites fixes bornent donc les calculs : **une seule réunion à la fois**, et **deux parties écrites par Cohere en même temps**, soit les deux workers qu'avait CrispASR. Une demande de plus attend son tour au lieu d'être refusée, et son annulation la retire de l'attente. Le tour se prend pour chaque partie de 30 s au plus, donc une dictée courte n'attend jamais la fin d'une réunion. Le direct n'entre pas dans cette limite, car `LIVE_MAX_SESSIONS` le borne déjà.

L'image se compile pour AVX2 par défaut. L'argument de construction `BLOOD_CPU` permet de viser AVX-512, deux fois plus rapide pour Cohere, si le serveur l'a.

### Retrait de `dictee-clean`

- `/v1/models` ne liste plus `dictee-clean`. Une requête qui l'envoie encore reçoit le texte brut, comme pour tout nom inconnu, donc un client mal réglé continue de marcher. L'agent passe Open WebUI sur `dictee` s'il est encore réglé sur ce nom.
- `cleanup.blood`, le mode `Clean`, les champs `instructions`, `cleaned` et `decision`, la mesure `llm_ms`, la carte de la page et la route `/settings/reset-instructions` sont supprimés. La maquette `design/dictee-server.bleed` suit.
- `LITELLM_URL`, `LITELLM_API_KEY` et `CLEANUP_MODEL` ne sont plus lus par dictee. s2s garde son propre usage de LiteLLM.
- Au premier démarrage, la base passe à la version 3 : les tâches `clean` encore gardées deviennent des tâches `raw`, qui rendent leur texte brut, et la colonne `instructions` est vidée. La colonne reste dans la table, non lue, pour que la version précédente puisse encore ouvrir la base.

### Mode appel

`s2s/conversation.yaml` appelle `http://dictee:8000/v1` avec le modèle `dictee` et la clé de la variable `DICTEE_API_KEY`. Elle porte la clé de service d'Open WebUI (`OPENWEBUI_SERVICE_KEY`) : sans en-tête d'utilisateur, dictee applique alors ses valeurs par défaut, sans glossaire, comme aujourd'hui. Chaque transcription d'un appel devient une tâche de dictee, donc elle s'écrit en base et s'efface après `TASK_RETENTION_HOURS`. C'est un changement : CrispASR ne gardait rien.

### Réglages

| Variable | Sort |
|---|---|
| `STT_ENGINE`, `LIVE_ENGINE` | Gardées, avec `blood` pour seule valeur. |
| `MODEL_DIR`, `STT_THREADS`, `LIVE_FR_MODEL_*`, `LIVE_EN_MODEL_*` | Nouvelles. |
| `ASR_MODEL_*`, `DIAR_MODEL_*`, `VAD_MODEL_*` | Gardées, avec de nouvelles valeurs. |
| `LIVE_MAX_SESSIONS` | Gardée. |
| `ASR_BACKEND`, `CRISPASR_*`, `DIAR_METHOD`, `LIVE_COMMAND`, `LIVE_MODEL_PATH`, `LIVE_VAD_MODEL_PATH`, `LIVE_STREAM_ARGS`, `LIVE_THREADS` | Supprimées. |
| `LITELLM_URL`, `LITELLM_API_KEY`, `CLEANUP_MODEL` | Supprimées de dictee. |

## Interdits du chantier

- Aucun texte transcrit ni terme de glossaire dans un journal ou un message d'erreur.
- Aucune route ne nomme le moteur ni n'en dépend.
- Aucun `hotwords` de blood-stt : il n'a rien changé sur les deux noms propres essayés. Le glossaire de dictee corrige le texte, comme aujourd'hui.

## Mise en service

Le chantier fait trois pull requests, fusionnées dans cet ordre. Chacune laisse dictee utilisable.

1. **Retrait de `dictee-clean`.**
2. **Moteur intégré.** dictee passe à blood-stt et s2s l'appelle. Le dossier `crispasr/` reste dans le dépôt, et son service reste dans le compose de production, arrêté mais prêt. Le tag `pre-moteur-blood` marque le commit d'avant.
3. **Sortie de CrispASR**, une fois les critères ci-dessous tenus sur le serveur.

Le compose de production vit dans Dokploy, hors du dépôt : le tag ne le restaure pas. Une copie du compose est donc prise avant la deuxième étape. Revenir en arrière consiste à remettre cette copie, à faire construire les images depuis le tag `pre-moteur-blood` et à redéployer. Les variables et le volume de CrispASR restent en production jusqu'à la troisième étape.

Le compose de production, son `.env` et les déploiements se modifient avec l'accord de l'utilisateur à chaque fois.

## Critères d'acceptation

Sur le serveur de production, qui a 6 cœurs x86_64. La présence d'AVX-512 y reste à lire ; les seuils valent dans les deux cas.

| Critère | Seuil |
|---|---|
| Dictée courte (environ 10 s) par l'API, machine au repos | 3 s au plus. |
| La même dictée pendant une réunion | 8 s au plus, avec un texte non vide. |
| Réunion d'une heure avec locuteurs | Plus rapide que les 581 s de CrispASR pour 65 min. |
| Mémoire de dictee pendant la plus longue réunion admise (2 h) et une dictée en direct | Sous 2,5 Go, pour une limite de conteneur à 3 Go. |
| Direct : texte final après la validation | 1 s au plus. |
| Mode appel | Le test `compat` passe. |
| Une vraie réunion et une semaine de dictée | L'utilisateur juge le texte et les locuteurs acceptables. |

Si le dernier critère échoue pour la dictée en fin de phrase, la première piste est un modèle de meilleure précision dans le même moteur, avant un retour à CrispASR : blood-stt lit Fluid Speech Pro avec 3,1 % de mots faux, pour 1,4 Go.

## Ce qui reste au constructeur

- Les noms internes, le découpage des fichiers de code et la longueur du filtre de rééchantillonnage.
- La façon de fabriquer de faux modèles pour les tests rapides, tant que ceux-ci tournent sans réseau ni vrai modèle.
- La forme exacte des textes du README.
