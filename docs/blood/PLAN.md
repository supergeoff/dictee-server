# Portage de dictee-server en Blood : plan

`SPEC.md` dit ce qu'il faut rendre. Ce plan dit dans quel ordre, et comment chaque module se vérifie.

## Règles

- Blood 0.0.26 est figé. Chacun lit `~/.blood/toolchains/v0.0.26/share/skill/SKILL.md` avant d'écrire.
- L'orchestrateur (Opus, effort low) écrit le squelette et intègre. Les porteurs (Sonnet, effort low) écrivent les modules. Les relecteurs (Opus, effort low) relisent chacun un module, sans l'avis du porteur.
- Six sous-agents tournent au plus en même temps, relecteurs compris. Un seul banc complet tourne à la fois, car ses mesures dépendent du processeur.
- Un porteur travaille dans un worktree à part (`worktrees/<module>`), créé depuis `blood/integration`. Il ne modifie que les fichiers de son module.
- Chaque intégration est un commit avec la ligne `Blood-Module: <nom>`, suivi du banc complet et d'un push. L'avancement se relit par `git log --grep '^Blood-Module:'`.
- Un module bloqué deux fois passe à un sous-agent Opus. S'il reste bloqué, il est noté avec sa preuve et les autres continuent.
- L'original de référence est un clone de `main` au commit `bf81aee`, hors du dépôt.

## Étape 1 : le banc (`bench/`)

Le banc est écrit en Blood dès le départ. Il lance le programme à tester avec de faux services (CrispASR, binaire de dictée en direct, serveur de voix, passerelle, fournisseur d'identité), joue les cas et compare les réponses enregistrées.

| Commande | Effet |
|---|---|
| `blood run bench.main -- record --target python` | Enregistre les réponses de l'original dans `bench/records/`. |
| `blood run bench.main -- replay --target python` | Rejoue les cas contre l'original. |
| `blood run bench.main -- replay --target blood` | Rejoue les cas contre la version Blood. |
| `blood run bench.main -- replay --only TRX,FMT` | Ne joue que les cas de ces familles. |
| `blood run bench.main -- perf` | Compare durée et mémoire des deux versions. |

Les seules valeurs neutralisées sont les dates, les identifiants aléatoires (`trn_`, `sess_`, clés, jetons), les durées mesurées dans les journaux, les octets d'un son encodé (comparé par son format et sa durée) et les écarts de la spec.

**Critère de fin :** deux passages de suite réussissent sur l'original, et une erreur volontaire dans une copie de l'original est détectée. La cible `python` reste après le retrait de l'original, car `record` et `perf` s'en servent avec une copie du tag `pre-blood`.

## Étape 2 : le squelette (orchestrateur)

Il contient `workspace.blood`, les `package.blood`, les types partagés, les services, les erreurs, l'écriture du JSON comme Python et le serveur HTTP. La tranche verticale complète est la lecture d'une tâche : configuration, serveur, clé, base, réponse JSON.

Interfaces communes, dans `dictee/src` :

| Fichier | Contenu |
|---|---|
| `types.blood` | `Word`, `Final`, `Partial`, `Mode`, `Format`, `GlossaryEntry`, `Profile`, `Task`, `TaskParams`. |
| `errors.blood` | `ApiError` et son enveloppe JSON, `EngineError` (`Unavailable`, `Overloaded`, `Failed`). |
| `engines.blood` | Services `FileTranscriber`, `LiveTranscriber`, `Synthesizer`. |
| `store.blood` | Services `Accounts` et `Tasks`. |
| `pytext.blood` | Règles de texte de Python : arrondi, flottants, JSON, espaces, `casefold`. |
| `conn.blood`, `ws.blood`, `wire.blood`, `lobby.blood`, `lanes.blood` | Lecture des requêtes, réponses, flux et WebSocket. |

**Critère de fin :** `blood check`, `blood lint` et `blood test` réussissent, et les cas `TSK-04` et `AUTH` passent.

## Étape 3 : les modules

Un module démarre quand ceux dont il dépend sont intégrés.

| Module | Origine | Comportements | Dépend de |
|---|---|---|---|
| `text` | `glossary.py`, `profile.py`, `modes.py` | GLO, TRX-01 à 05 | squelette |
| `formats` | `formats.py`, `speakers.py` | FMT | squelette |
| `media` | `audio.py`, `cuts.py` | ENV-06 à 09, CUT | squelette |
| `store` | `db.py`, `taskstore.py` | DB, TSK-10 à 17 | squelette |
| `upload` | `upload.py` | ENV-01 à 05, ENV-10, ENV-11 | squelette |
| `engine-file` | `engines/crispasr.py` | CSP | squelette |
| `engine-live` | `engines/crispasr_stream.py` | LIV | squelette |
| `engine-voice` | `engines/openai_tts.py` | TTS-14, TTS-15 | squelette |
| `cleanup` | `cleanup.py` | CLN | squelette |
| `gate` | `s2s/gate/gate.py` | GAT, CPL-07 | squelette |
| `crispasr` | `pull-models.sh`, `serve.sh` | CPL-08 | squelette |
| `runner` | `runner.py`, `processing.py` | EXE | `store`, `media`, `engine-file`, `cleanup` |
| `transcribe` | `transcribe.py`, `tasks_api.py` | TRX, SSE, TSK-01 à 09 | `runner`, `upload`, `formats`, `text` |
| `speech` | `speech.py` | TTS | `engine-voice`, `media` |
| `realtime` | `live.py` | RT | `engine-live`, `text` |
| `web` | `web.py`, gabarits | WEB, htmx | `store`, `speech` |
| `app` | `app.py`, `lifecycle.py`, `settings.py` | CFG, LOG, RUN, CPL | tous les précédents |
| `tools-run` | `integration/`, `make-env.sh`, `Makefile` | OUT-06 à 16, CPL-10 | `app` |
| `tools-s2s` | `compat_test.py`, `probe_litellm.py`, `sync-stack-ui.sh` | OUT-01 à 05, CPL-09 | `gate` |

Chaque module de l'application se vérifie depuis son worktree :

```bash
blood check && blood lint && blood test && blood run bench.main -- replay --target blood --only <familles>
```

Un module qui n'a pas encore de route se vérifie par ses tests Blood, et ses cas du banc passent au plus tard avec le module qui l'expose. Le banc complet accepte pendant la nuit une liste écrite de familles pas encore branchées, qui doit être vide à la fin.

## Étape 4 : les images et la CI

- Les Dockerfiles téléchargent Blood 0.0.26, vérifient son empreinte et compilent dans une première étape. L'étape finale ne contient que le binaire et ses programmes externes.
- La CI lance `blood check`, `blood lint`, `blood test`, le banc, puis construit les images `dictee` et `gate`.
- `blood run tools.main -- integration`, `down`, `s2s-check` et `sync-stack-ui` remplacent le `Makefile`.

## Étape 5 : le nettoyage

1. L'ancien code, ses tests, `pyproject.toml`, `uv.lock`, les scripts shell et le `Makefile` sont supprimés.
2. `README.md` et `AGENTS.md` décrivent la version Blood. Une commande de vérification remplace `make test`.
3. Un relecteur Opus neuf relit le dépôt entier, puis ses constats sont corrigés.
4. Les conditions de la section 9 de la spec sont vérifiées sur un clone neuf.

## Étape 6 : les vrais modèles, le tag et la PR

1. L'essai avec les vrais modèles tourne sur la machine de développement si ses prérequis sont remplis, dès que `tools-run` est intégré.
2. Le tag `pre-blood` est posé et poussé, puis la PR est ouverte.
3. Le rapport du matin est affiché.

## Ordre d'abandon si le temps manque

L'ordre suit l'utilité : dictee, le relais, les scripts de CrispASR, puis `tools-run` et `tools-s2s`. Un module manquant empêche l'ouverture de la PR, et le rapport le dit.
