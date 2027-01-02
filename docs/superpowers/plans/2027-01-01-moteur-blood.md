# Moteur de transcription intégré : plan d'implémentation

> **Pour l'agent qui exécute :** lis le skill `subagent-driven-development` (recommandé) ou `executing-plans`, et suis ce plan tâche par tâche. Les cases `- [ ]` servent au suivi.

**Goal:** dictee transcrit lui-même avec la bibliothèque `ears` de blood-stt, et `dictee-clean` puis CrispASR sortent du dépôt.

**Architecture:** Deux nouveaux adaptateurs, `BloodFile` et `BloodLive`, remplissent les services existants `FileTranscriber` et `LiveTranscriber` de `dictee/src/engines.blood`. Les modèles s'ouvrent au démarrage et se partagent en lecture. Les routes, les tâches et les formats ne changent pas.

**Tech Stack:** Blood 0.0.28, `ears` (blood-stt, commit épinglé), ffmpeg pour décoder les fichiers, Docker.

**Spec:** `docs/superpowers/specs/2027-01-01-moteur-blood-design.md`

## Global Constraints

- Dépendance `ears` au commit `2fb772b29bbe92bda003717d8d09748d4e8bf197`, droits `.Clock`, `.Fs`, `.Scheduler`. Ne prends pas `ears_metal`.
- Aucun texte transcrit ni terme de glossaire dans un journal ou une erreur.
- Aucune route ne nomme le moteur ni n'en dépend. Les signatures de `engines.blood` ne changent pas.
- Commentaires, documentation et commits en français, identifiants en anglais.
- Le test s'écrit avant le code. Les tests rapides tournent sans réseau ni vrai modèle.
- Vérification de chaque tâche, depuis la racine : `blood check && blood lint && blood test --skip-tag verify`. Les tests `verify` se jouent avec `blood test` à la fin de chaque lot.
- Travail sur une branche par lot. Ni pull request, ni fusion, ni déploiement, ni écriture dans Dokploy sans l'accord de l'utilisateur.

## Review Focus

- L'état partagé entre requêtes : rien ne doit modifier un modèle après son ouverture, et la langue passe à chaque appel.
- L'annulation : une tâche annulée libère le processeur à la fin de la partie en cours, sans enregistrer de résultat.
- Le direct : chaque mot part une seule fois en `Partial`, et aucun son n'est perdu entre un `Commit` et la suite.
- L'ouverture d'une base existante qui contient des tâches `clean`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `dictee/src/engine_blood.blood` | Ouverture des modèles et adaptateur `BloodFile`. |
| `dictee/src/engine_blood_live.blood` | Adaptateur `BloodLive`. |
| `dictee/src/spread.blood` | Répartition des mots sur les passages parlés. |
| `dictee/src/resample.blood` | Rééchantillonnage du direct vers 16 kHz. |
| `dictee/src/pull.blood` | Téléchargement vérifié des modèles. |
| `engine_file.blood`, `engine_live.blood`, `cleanup.blood` et leurs tests | Supprimés. |

---

# Lot 1 : retrait de `dictee-clean`

### Tâche 1 : retirer la reformulation du traitement et de l'API

**Files:**
- Delete: `dictee/src/cleanup.blood`, `dictee/src/cleanup_tests.blood`
- Modify: `dictee/src/modes.blood`, `types.blood`, `processing.blood`, `transcribe.blood`, `tasks_api.blood`, `runner.blood`, `journal.blood`, `settings.blood`, `realtime.blood` (commentaire) et leurs tests, `generated_tests.blood`, `tools/src/run.blood`, `run_fast.blood`, `run_env.blood`, `run_tests.blood`

**Interfaces:**
- Produces: `Mode { Raw, Diarize }` ; `TaskParams { language, mode, glossary }` ; `TaskResult { text, words, segments, duration, language }` ; `resolve_mode("dictee-clean", f)` rend `.Raw`, et `.Diarize` avec `diarized_json`.

- [ ] **Étape 1 : écrire les tests qui échouent**, dans `modes_tests.blood` et `settings_tests.blood`. Reprends la fabrique d'environnement de ce second fichier, sans les variables `LITELLM_*`.

```blood
test "dictee-clean rend le texte brut, comme un nom inconnu" {
    for format in ["json", "text", "srt"] {
        assert (try resolve_mode("dictee-clean", format)) is .Ok(.Raw)
    }
    for name in MODELS { assert name != "dictee-clean" }
}
```

  Ajoute dans `settings_tests.blood` un test `"dictee démarre sans passerelle LLM"` : `read_settings` réussit sans `LITELLM_URL`, `LITELLM_API_KEY` ni `CLEANUP_MODEL`.
- [ ] **Étape 2 : constater l'échec** avec `blood test dictee --skip-tag verify`.
- [ ] **Étape 3 : supprimer.** Retire `.Clean`, `instructions`, `cleaned`, `decision`, `llm_ms`, les branches `clean_up` de `transcribe.blood` et le contrôle `clean` de `tools`. Déplace dans `upstream.blood` ce que `engine_voice.blood` utilise encore et que `cleanup.blood` aurait porté. `instructions` sort aussi de `TaskParams.digest` et de la colonne `params`.
- [ ] **Étape 4 : adapter les modèles vérifiés.** `identical_model_tests.blood` et `identical_model_real_tests.blood` n'ont que la reformulation comme réglage variable : remplace-la par le glossaire, et garde la même propriété (deux envois aux réglages différents ne se rejoignent pas).
- [ ] **Étape 5 : vérifier** : la commande commune passe, et `grep -rniE 'dictee-clean|cleanup|llm_ms|litellm' dictee/src` ne rend que le test de l'étape 1.
- [ ] **Étape 6 : commit** `Retire la reformulation du traitement et de l'API`.

### Tâche 2 : retirer les consignes de la page et de la base

**Files:**
- Modify: `dictee/src/store.blood`, `profile.blood`, `web.blood`, `web_page.blood` et leurs tests, `design/dictee-server.bleed`, `README.md`

**Interfaces:**
- Consumes: `Mode` et `TaskParams` de la tâche 1.
- Produces: `Profile { glossary, voice }` ; `SCHEMA_VERSION = 3`.

- [ ] **Étape 1 : écrire les tests qui échouent.**
  - `store_tests.blood`, `"une base en version 2 garde ses tâches clean comme tâches brutes"` : crée une base avec le schéma actuel, `user_version = 2`, un compte dont `instructions` vaut `x`, et une tâche terminée `mode = 'clean'` dont le résultat JSON porte `text`, `cleaned` et `decision`. Après `prepare_store`, `Tasks.find` rend la tâche en mode `.Raw` avec `text`, `instructions` est vide, et `user_version` vaut 3. Un second `prepare_store` ne change rien.
  - `web_routes_tests.blood` : la page ne contient plus « Consignes de reformulation », et `POST /settings/reset-instructions` rend 404.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : écrire la migration**, dans `prepare_store`, après `TASKS_SCHEMA` et avant l'écriture de `user_version` :

```sql
update tasks set mode = 'raw' where mode = 'clean';
update settings set instructions = '';
```

  La colonne `instructions` reste dans `SCHEMA` avec son défaut vide, car la version précédente doit pouvoir ouvrir la base. Plus aucune requête ne la lit ni ne l'écrit. La condition `mode != 'clean' or …decision` de la recherche de tâche identique disparaît.
- [ ] **Étape 4 : retirer la carte, le champ et la route**, puis la carte de la maquette. Si Bleed n'est pas disponible sur la machine, laisse la maquette et signale-le dans le compte rendu : ne modifie pas l'archive à la main.
- [ ] **Étape 5 : vérifier** la commande commune et `blood test`, puis regarder la page avec `blood run` et une capture.
- [ ] **Étape 6 : commit** `Retire les consignes de la page et de la base`.

**Fin du lot 1.** Montre le résultat à l'utilisateur et demande l'accord pour la pull request. Rappelle que le modèle de transcription réglé dans Open WebUI passe à `dictee` s'il vaut encore `dictee-clean`.

---

# Lot 2 : moteur intégré

### Tâche 3 : télécharger et ouvrir les modèles

**Files:**
- Create: `dictee/src/pull.blood` et `pull_tests.blood` (copiés de `crispasr/src/`), `dictee/src/engine_blood.blood`, `dictee/src/engine_blood_tests.blood`
- Modify: `dictee/package.blood`, `dictee/package.lock`, le verrou de la racine, `dictee/src/main.blood`, `dictee/src/settings.blood`

**Interfaces:**
- Produces:

```blood
pub struct FileModels { pub asr: ears.cohere.Cohere, pub vad: ears.vad.Vad, pub who: ears.who.Who }
pub struct LiveModels { pub all: Vec<ears.session.Models> }
pub struct BadModel { pub message: str }   // « <fichier> : <raison> »
pub fn open_file_models(dir: str) -> FileModels needs { std.sys.Fs, std.tasks.Tasks, ears.card.Cards } fails { BadModel }
pub fn open_live_models(dir: str) -> LiveModels needs { std.sys.Fs, std.tasks.Tasks } fails { BadModel }
pub fn pull_models(dir: str) -> u8
```

- [ ] **Étape 1 : ajouter la dépendance**, puis lancer `blood pkg lock` à la racine et pour `dictee/package.lock`, que le Dockerfile copie.

```blood
Dep {
    name: "ears"
    source: .Git {
        url: "https://github.com/forktheseguys/blood-stt.git"
        rev: "2fb772b29bbe92bda003717d8d09748d4e8bf197"
        path: "pkg/ears"
    }
    caps: [.Clock, .Fs, .Scheduler]
}
```

- [ ] **Étape 2 : écrire les tests qui échouent.** Un dossier vide donne `BadModel` avec `asr.gguf` dans le message. Un `asr.gguf` de 16 octets nuls aussi, sans panique. Le téléchargement reprend les tests de `crispasr`, avec les cinq fichiers de la spec et leurs cinq couples de variables.
- [ ] **Étape 3 : écrire l'ouverture.** La lecture passe par `ears.voice.read` et `ears.gguf.Gguf.parse`. Refuse un GGUF dont `g.word("general.architecture", "")` n'est pas `cohere_v2`, avant `ears.cohere.Cohere.load`. Le détecteur de voix vient de `ears.vad.Vad.from_onnx`, Nemotron de `ears.who.open`, et chaque fichier du direct de `ears.voice.models`. Appelle `std.mem.trim_heap()` à la fin.
- [ ] **Étape 4 : brancher la commande** `dictee pull-models` dans `main`, à côté de `healthcheck`, avec `MODEL_DIR` (défaut `/models/current`) comme dossier. L'ouverture au démarrage attend la tâche 8.
- [ ] **Étape 5 : vérifier** la commande commune, puis avec le réseau : `dictee pull-models` dans un dossier temporaire deux fois de suite. Le second passage ne télécharge rien.
- [ ] **Étape 6 : commit** `Télécharge et ouvre les modèles de blood-stt`.

Valeurs à utiliser, vérifiées le 1er janvier 2027 :

| Variable | Adresse, sous `https://huggingface.co/` | SHA-256 |
|---|---|---|
| `ASR_MODEL` | `handy-computer/cohere-transcribe-2.0-nano-gguf/resolve/e964315c3683c5c767418452ccce0819f455ac11/cohere-transcribe-2.0-nano-Q4_K_M.gguf` | `96685bb54510d43e6cd7c729d02931a232466721cc4de3cec5d5d4f3438bcf81` |
| `DIAR_MODEL` | `nvidia/Nemotron-3-Diarization/resolve/52a432672732425e4c19765b9fec9b5810e6f4ba/Nemotron-3-Diarization.q8_0.gguf` | `08456d9e22cd9a323c0364d98375f3746d6e68507ebb705cd46438c534c7a3a1` |
| `VAD_MODEL` | `TelegramMessenger/TinyASR/resolve/688bb321efd4609a4ff1378647faba0a6ce4e48e/models/silero_vad.onnx.gz` | `4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13` |
| `LIVE_FR_MODEL` | `TelegramMessenger/TinyASR/resolve/688bb321efd4609a4ff1378647faba0a6ce4e48e/models/fr-de.tzf.gz` | `bad824503ae2250abab9004e36e863746e540209e01200a2294314e185a6b226` |
| `LIVE_EN_MODEL` | `TelegramMessenger/TinyASR/resolve/688bb321efd4609a4ff1378647faba0a6ce4e48e/models/en-es-it-pt.tzf.gz` | `7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20` |

### Tâche 4 : transcrire un morceau

**Files:**
- Create: `dictee/src/spread.blood`, `dictee/src/spread_tests.blood`
- Modify: `dictee/src/engine_blood.blood`, `engine_blood_tests.blood`

**Interfaces:**
- Consumes: `FileModels`.
- Produces:

```blood
/// Les mots de `text` répartis sur les images parlées (40 ms chacune) de `speech[from..to]`, décalés de `offset` secondes.
pub fn spread_words(text: str, speech: [bool], from: u64, to: u64, offset: f64, speaker: Option<str>) -> Vec<Word>
/// Ce qui écrit un son de 30 s au plus. Les tests en donnent un faux.
pub shareable service Writer { fn write(sound: [f32], language: str) -> str; }
pub fn hear_piece(x: [f32], speech: [bool], language: str, offset: f64, speaker: Option<str>) -> Option<Vec<Word>> needs { Writer, std.tasks.Tasks }
```

  `hear_piece` rend `None` quand l'appelant est annulé. `hear_piece` laisse au `Writer` la seule partie qui exige un vrai modèle, ce qui rend tout le reste testable sans fichier.

- [ ] **Étape 1 : écrire les tests qui échouent.**

```blood
test "les mots se répartissent sur la voix, sans tomber dans le silence" {
    // 1 s de voix, 2 s de silence, 1 s de voix.
    let speech: Vec<bool> = []
    for i in 0..100 { speech.push(i < 25 || i >= 75) }
    let words = spread_words("aaaa bbbb cccc dddd", speech.view_of(), 0, 100, 10.0, .None)
    assert words.len() == 4
    assert words[0].start == 10.0 && words[3].end == 14.0
    assert words[1].end <= 11.0 && words[2].start >= 13.0
    for i in 1..4 { assert words[i].start >= words[i - 1].end }
}
```

  Ajoute : texte vide rend une liste vide ; aucune image parlée répartit sur toute la partie ; un `Writer` faux reçoit la langue demandée et des sons de 30 s au plus pour 70 s de voix ; un morceau sans voix n'appelle jamais le `Writer` ; un appelant annulé rend `None` après la partie en cours.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : écrire `spread_words`.** Chaque mot reçoit une part du temps parlé proportionnelle à son nombre de caractères. Son début est l'instant où commence sa part et sa fin celui où elle s'arrête, lus dans la liste des images parlées.
- [ ] **Étape 4 : écrire `hear_piece` et `BloodFile.transcribe_chunk`**, sur ce modèle, vérifié par le prototype (3,6 % de mots faux) :

```blood
for p in ears.whole.pieces(speech, 1) {
    if std.tasks.scope_cancelled() { return .None }
    // 480 ms de silence devant : sans lui, le modèle peut manquer le premier mot.
    let sound = Vec.filled<f32>(7680, 0.0)
    ears.num.append(mut sound, x[p.0 * 640..std.num.min(p.1 * 640, x.len())])
    let text = Writer.write(sound, language)
    // puis spread_words sur p.0..p.1
}
```

  `speech` vient de `ears.whole.voiced(vad, 0.5, 0.35, x, true)`. Le vrai `Writer` appelle `Cohere.hear(sound, language)`, avec `""` pour `auto`, une langue sans région, et le fournisseur `ears.card.Cards.No`. Le texte du `Final` est celui des parties jointes par une espace. Une annulation rend `EngineError.Unavailable`, comme le fait déjà `whole_pass`.
- [ ] **Étape 5 : ajouter le test sur vrai modèle** `"Cohere écrit une phrase connue"`, marqué `@tag("models")`, qui lit `DICTEE_TEST_MODELS` et s'arrête sans échec quand la variable manque. Sa voix vient d'un WAV donné par `DICTEE_TEST_WAV`, jamais du dépôt.
- [ ] **Étape 6 : vérifier** la commande commune, puis le test `models` avec les fichiers de la tâche 3.
- [ ] **Étape 7 : commit** `Transcrit un morceau avec Cohere Transcribe`.

### Tâche 5 : transcrire une réunion avec ses locuteurs

**Files:**
- Modify: `dictee/src/engine_blood.blood`, `engine_blood_tests.blood`

**Interfaces:**
- Consumes: `hear_piece`, `FileModels.who`.
- Produces: `pub layer BloodFile(models: FileModels, threads: u64): FileTranscriber`, avec `marks_speakers()` vrai, `stream_chunk_s()` à 15, `ready()` vrai.

- [ ] **Étape 1 : écrire les tests qui échouent**, avec un `Writer` faux et des tours fabriqués : deux personnes donnent des mots `speaker` « 0 » puis « 1 », dont les instants restent dans leur tour ; `label_speakers` puis `build_segments` en font les segments A et B ; une annulation entre deux tours rend `Unavailable` et le `Writer` n'est plus appelé.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : écrire `transcribe_speakers`.**

```blood
let room = ears.who.Room.new()
let at: u64 = 0
while at < x.len() {
    if std.tasks.scope_cancelled() { fail EngineError.Unavailable }
    at = std.num.min(at + 480_000, x.len())
    models.who.hear(mut room, x[..at], at == x.len())
}
for turn in ears.talk.parts(room.chances, 2000) { /* x[turn.a * 640..turn.b * 640], puis hear_piece avec turn.who */ }
```

  `turn.b` peut dépasser la fin du son : borne-le. Les tours dont le texte est vide ne donnent aucun mot.
- [ ] **Étape 4 : borner les fils.** Fournis `ears.par.Few(threads)` autour d'un morceau et `ears.par.Few((threads + 1) / 2)` autour d'une réunion.
- [ ] **Étape 5 : borner les calculs simultanés.** Un jeton unique couvre toute la réunion, et deux jetons couvrent chaque appel au `Writer`, réunions comprises. Cherche d'abord un sémaphore dans `std.sync` ; sinon, un `Channel` borné rempli de jetons suffit. L'attente s'arrête à l'annulation, et le jeton se rend par `defer`. Teste avec un `Writer` faux qui compte : 5 dictées et 2 réunions lancées ensemble ne dépassent jamais 2 appels simultanés, une seule réunion avance, une dictée finit avant la réunion en cours, et une demande annulée pendant l'attente ne garde aucun jeton.
- [ ] **Étape 6 : écrire `speakers_progress`** : `elapsed * MEETING_SPEED`, avec `MEETING_SPEED = 10.0` en attendant la mesure de la tâche 10. L'appelant borne déjà le résultat.
- [ ] **Étape 7 : vérifier** la commande commune, puis un test `models` sur une réunion donnée par l'environnement : au moins deux personnes, et une annulation rendue en moins de 5 s.
- [ ] **Étape 8 : commit** `Transcrit une réunion avec Nemotron et Cohere`.

### Tâche 6 : rééchantillonner le direct

**Files:**
- Create: `dictee/src/resample.blood`, `dictee/src/resample_tests.blood`

**Interfaces:**
- Produces: `Resampler.new(rate: u64) -> Resampler` ; `Resampler.push(mut r, pcm: [u8]) -> Vec<f32>` ; `Resampler.finish(mut r) -> Vec<f32>`, qui rend les derniers échantillons et remet l'état à neuf.

- [ ] **Étape 1 : écrire les tests qui échouent.** À 16 kHz, la sortie vaut l'entrée divisée par 32768. À 24 kHz, une sinusoïde de 1 kHz garde son amplitude à 2 % près, et une de 10 kHz tombe sous 2 %. Envoyer 1 s d'un coup ou par blocs de 7 échantillons donne exactement la même sortie. `push` puis `finish` rendent `durée × 16000` échantillons, à un près, pour 8000, 24000, 44100 et 48000 Hz.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : écrire le filtre** : sinus cardinal fenêtré (Hann), 16 passages par zéro de chaque côté, coupure à 0,45 fois la plus petite des deux fréquences. Garde l'historique nécessaire et la position exacte en entiers, jamais en flottants cumulés.
- [ ] **Étape 4 : vérifier** la commande commune.
- [ ] **Étape 5 : commit** `Rééchantillonne le son du direct`.

### Tâche 7 : dicter en direct

**Files:**
- Create: `dictee/src/engine_blood_live.blood`, `dictee/src/engine_blood_live_tests.blood`

**Interfaces:**
- Consumes: `LiveModels`, `Resampler`, et les types `LiveIn`, `LiveOut`, `LiveOptions`.
- Produces: `pub layer BloodLive(models: LiveModels, max_sessions: u64, threads: u64): LiveTranscriber`, et le service interne que les tests remplacent :

```blood
pub shareable service Ear { fn open(language: str) -> Option<Hearing>; }
// Hearing.hear(mut h, x: [f32]) -> str rend tous les mots stables depuis le début de la prise ; Hearing.end(mut h) -> str rend le texte entier.
```

- [ ] **Étape 1 : écrire les tests qui échouent**, avec une oreille fausse qui suit un scénario :

| Test | Attendu |
|---|---|
| Mots stables « a », puis « a b », puis « a b », puis « a b c » | `Partial` « a », « ` b` », « ` c` ». |
| `Commit` | `Final` avec le texte entier, puis `Committed`. |
| Deux `Commit` avec du son entre eux | Deux `Final` dans l'ordre, sans mot de l'un dans l'autre. |
| `Clear`, puis du son, puis `Commit` | `Cleared`, et aucun mot d'avant le `Clear` dans le `Final`. |
| `Commit` sans aucun mot | `Final` vide, puis `Committed`. |
| Session de trop | `Failed(.Overloaded)`, et la place se libère à la fin d'une autre. |
| Langue `ja` | `Failed(.Failed)`. |
| Langue `auto` | Le premier fichier, avec le français. |
| Plus de 120 s en attente | `Overloaded`, et la session continue. |
| Fermeture de l'entrée | La sortie se ferme sans autre message. |

- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : écrire la session.** La première réponse est `Opened`, comme aujourd'hui : vérifie dans `engine_live.blood` et `realtime.blood` quand la route l'attend. À chaque tour, vide d'abord l'entrée avec `try_recv`, compte les secondes en attente, puis calcule au plus 0,2 s de son. Au `Commit`, donne `Resampler.finish` à l'oreille avant `end`. La vraie oreille tient un `ears.voice.Voice.new(models, langue)`, et compare `Voice.words()` à ce qui est déjà parti. Si le texte stable ne commence plus par ce qui est parti, n'émets rien : le `Final` corrige.
- [ ] **Étape 4 : vérifier** la commande commune, puis un test `models` : 30 s de parole envoyées à vitesse réelle par deux sessions simultanées, un `Commit` au milieu, `Final` en moins de 1 s.
- [ ] **Étape 5 : commit** `Dicte en direct avec TinyASR`.

### Tâche 8 : brancher le moteur et construire l'image

**Files:**
- Delete: `dictee/src/engine_file.blood`, `engine_file_tests.blood`, `engine_live.blood`, `engine_live_tests.blood`
- Modify: `dictee/src/main.blood`, `settings.blood`, `settings_tests.blood`, `upstream.blood`, `dictee/Dockerfile`, `compose.integration.yaml`, les tests qui citent CrispASR

**Interfaces:**
- Consumes: tout ce que produisent les tâches 3 à 7.
- Produces: `Settings.model_dir`, `Settings.stt_threads` ; `STT_ENGINE` et `LIVE_ENGINE` valent `blood`.

- [ ] **Étape 1 : écrire les tests qui échouent** : sans variable `CRISPASR_*`, `read_settings` réussit ; `STT_ENGINE=crispasr` échoue en nommant la variable ; `STT_THREADS=0` échoue ; `SETTING_NAMES` ne contient plus les variables que la spec supprime.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : brancher.** Ouvre les modèles avant le bloc `provide` qui les utilise et avant l'écoute. Un `BadModel` écrit `startup error: <message>` et rend 1. Déplace d'abord `base_url` et ce que `engine_voice.blood` utilise encore de `engine_file.blood` vers `upstream.blood`, puis supprime les anciens adaptateurs et `shell_words`.
- [ ] **Étape 4 : image.** Supprime l'étape `crispasr`, `CRISPASR_VERSION`, `LD_LIBRARY_PATH` et le `PATH` ajouté. Ajoute `ARG BLOOD_CPU=x86-64-v3`, exporté pour `blood build` sur amd64 seulement. `ffmpeg` reste.
- [ ] **Étape 5 : compose de test.** Le service `dictee-models` construit la même image, lance `dictee pull-models` en `user: "0"` sur le volume `dictee-models`, avec 512 Mo. dictee en dépend (`service_completed_successfully`), monte le volume en lecture seule, et garde 3 Go. Les services `crispasr` et `crispasr-models` sortent de ce compose.
- [ ] **Étape 6 : vérifier** la commande commune, `blood test`, puis `docker build dictee`. `grep -rniE 'crispasr' dictee` ne rend rien.
- [ ] **Étape 7 : commit** `Branche blood-stt et retire CrispASR de dictee`.

### Tâche 9 : adapter le mode appel et les outils

**Files:**
- Delete: `tools/src/run_crispasr.blood`, `tools/src/run_live_words.blood`
- Modify: `s2s/conversation.yaml`, `s2s/README.md`, `tools/src/main.blood`, `run.blood`, `run_env.blood`, `run_state.blood`, `run_common.blood`, `s2scheck.blood`, `run_tests.blood`

**Interfaces:**
- Consumes: les variables et le service `dictee-models` de la tâche 8.
- Produces: `DICTEE_API_KEY` pour s2s.

- [ ] **Étape 1 : écrire les tests qui échouent** : `run_env_file` porte les dix variables de modèles de la tâche 3, et aucune variable `CRISPASR_*`, `DIAR_METHOD`, `LITELLM_*` ni `CLEANUP_MODEL` ; l'aide ne cite plus `check-crispasr` ni `live-words` ; `s2s-check` attend l'adresse `http://dictee:8000/v1`.
- [ ] **Étape 2 : constater l'échec.**
- [ ] **Étape 3 : modifier s2s** :

```yaml
openai_stt_base_url: http://dictee:8000/v1
openai_stt_api_key: {env: DICTEE_API_KEY}
openai_stt_model: dictee
```

- [ ] **Étape 4 : nettoyer les outils.** Avant de supprimer un fichier, déplace dans `run_common.blood` les fonctions que d'autres modules appellent (`run_round`, `run_resample`). Les contrôles mémoire et de redémarrage visent `dictee` au lieu de `crispasr`. `CRISPASR_VERSION` n'est plus demandée.
- [ ] **Étape 5 : vérifier** la commande commune, puis `blood run tools.main -- integration` sur une machine avec Docker. Cette commande demande `PTTS_MODEL` et `HF_TOKEN`, que l'utilisateur pose dans l'environnement. Tous les contrôles passent.
- [ ] **Étape 6 : commit** `Fait passer le mode appel et les outils par dictee`.

### Tâche 10 : documenter, mettre en service et mesurer

**Files:**
- Modify: `README.md`, `docs/superpowers/specs/2026-10-31-dictee-server-design.md` (sections 1 et 3 à 8), `docs/blood/SPEC.md`, `docs/blood/couverture/*.md`, `dictee/src/engine_blood.blood` (`MEETING_SPEED`)

- [ ] **Étape 1 : mettre les documents à jour** : moteurs, variables, mémoire, instants approchés des mots, licences de Cohere Transcribe 2 Nano, TinyASR et blood-stt (Apache 2.0), de Nemotron 3 Diarization (OpenMDW 1.1) et de silero (MIT). Relis la licence sur la page de chaque modèle avant de l'écrire.
- [ ] **Étape 2 : relire le lot entier** avec le skill `quality-gates`, puis commit `Documente le moteur intégré`.
- [ ] **Étape 3 : demander l'accord** pour la pull request, puis pour la fusion et le tag `pre-moteur-blood` sur le commit d'avant.
- [ ] **Étape 4 : préparer la production.** Lis si le processeur du serveur a AVX-512 (`grep -c avx512f /proc/cpuinfo`) : si oui, propose `BLOOD_CPU=x86-64-v4`. Présente à l'utilisateur la différence exacte du compose et du `.env` (sans valeur secrète) : service `dictee-models`, volume, limite de 3 Go, nouvelles variables, `DICTEE_API_KEY` pour s2s. Enregistre une copie du compose actuel hors du dépôt pour le retour arrière. Garde `crispasr`, son volume et ses variables, service arrêté. Un ancien `.env` porte `ASR_MODEL_*`, `DIAR_MODEL_*` et `VAD_MODEL_*` pour l'ancien moteur : si le compose reprend ces noms pour `dictee-models`, les anciens fichiers sont téléchargés et dictee refuse de démarrer. Retire ou remplace ces six variables (ou écris les valeurs en toutes lettres dans le compose), retire `STT_ENGINE` et `LIVE_ENGINE`, et déploie dictee avec `DICTEE_API_KEY` renseignée pour s2s avant le nouveau `s2s/conversation.yaml`.
- [ ] **Étape 5 : déployer avec son accord**, puis relever chaque critère de la spec et l'écrire dans le README. Le test `compat` vérifie le mode appel.
- [ ] **Étape 6 : régler `MEETING_SPEED`** sur la vitesse mesurée, arrondie vers le bas.

Si un critère échoue, arrête-toi, donne la mesure à l'utilisateur et propose le retour au tag, avec la copie du compose.

---

# Lot 3 : sortie de CrispASR

### Tâche 11 : supprimer CrispASR

Ne commence qu'après l'accord de l'utilisateur sur l'usage réel (dernier critère de la spec).

**Files:**
- Delete: `crispasr/`
- Modify: `workspace.blood`, le verrou de la racine, `.github/dependabot.yml`, `AGENTS.md`, `README.md`

- [ ] **Étape 1 : supprimer** le dossier, son membre dans `workspace.blood` et son répertoire dans `dependabot.yml`. Dans `AGENTS.md`, retire l'interdit sur la version de CrispASR et ajoute : « Ne change pas le commit de blood-stt sans rejouer les tests `models`. »
- [ ] **Étape 2 : vérifier** la commande commune et `blood test`. `grep -rniIl crispasr . --exclude-dir=.git` ne rend que les specs, les plans et `docs/blood/`.
- [ ] **Étape 3 : commit** `Supprime CrispASR`, puis demander l'accord pour la pull request.
- [ ] **Étape 4 : nettoyer la production avec l'accord de l'utilisateur** : services `crispasr` et `crispasr-models`, leur volume et leurs variables. Le retour arrière par le tag demande alors de retélécharger les anciens modèles.
- [ ] **Étape 5 : archiver** : déplacer la spec, son schéma et ce plan dans `docs/archive/`, et corriger les liens du README.
