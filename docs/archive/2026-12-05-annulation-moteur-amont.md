# Annulation d'une réunion : plan d'implémentation

> **Pour les agents :** sous-skill requis : superpowers:subagent-driven-development (ou superpowers:executing-plans) pour dérouler ce plan tâche par tâche. Les étapes se cochent (`- [ ]`).

**But :** retirer le contournement de la PR #28 pour que dictee ferme sa requête au serveur CrispASR quand une réunion est annulée.

**Architecture :** le commit `87ab547` est annulé par `git revert`, ce qui rend à l'adaptateur `crispasr` l'annulation de sa requête HTTP et à la file des tâches longues son fonctionnement sans attente du moteur. Un test prouve la coupure de la requête, puis la documentation décrit l'arrêt du serveur CrispASR 0.8.56.

**Stack :** Python 3.13, httpx, pytest (lancé par `make test` dans l'image de test, avec Podman en guise de Docker sur la devbox).

**Spec :** `docs/superpowers/specs/2026-12-05-annulation-moteur-amont-design.md`

## Contraintes globales

- Travail dans le worktree `/home/supergeoff/projects/dictee-server-615`, sur la branche `fix/annulation-moteur-amont`, partie de `origin/main` (`b0ddd6b`).
- `make test` se lance depuis la racine du worktree. `ARGS` prend des chemins relatifs à `dictee/` : `make test ARGS="tests/test_engine_crispasr.py::<nom>"`.
- Aucun push, aucune PR, aucune fusion et aucune action dans Dokploy : Geoff les fait ou les autorise après le plan.
- Documentation et messages de commit en français, en phrases complètes. Chaque message de commit se termine par la ligne `Co-Authored-By` du modèle qui écrit le commit (Claude Haiku 5.5 pour un agent Haiku), puis par la ligne :
  `Claude-Session: https://claude.ai/code/session_01TWBpD3F5wL7qQ3jHpVoPgj`
- La version minimale de CrispASR pour ce code est 0.8.56 ; le dépôt n'écrit aucune version (`AGENTS.md`).

## Points de revue

- Une réunion annulée pendant sa requête : la requête est coupée avant la réponse du serveur (nouveau test de la tâche 1).
- Une réunion annulée pendant sa requête : le fichier envoyé est fermé tout de suite (`test_the_sent_file_is_closed_after_a_cancellation`, rétabli par le revert).
- Une réunion annulée ne laisse aucune tâche asyncio derrière elle (`test_closing_the_stream_stops_the_request_and_the_progress_estimate`, rétabli par le revert).
- Une erreur levée par `on_progress` arrive à l'appelant et annule la requête (`test_an_error_raised_by_on_progress_reaches_the_caller`, inchangé).
- Un fichier sans locuteurs annulé garde son comportement par morceaux (tests de morceaux existants, inchangés).

---

### Tâche 1 : annuler le contournement et prouver la coupure de la requête

**Fichiers :**
- Annulés par `git revert --no-commit 87ab547` : `README.md`, `dictee/src/dictee/app.py`, `dictee/src/dictee/engines/crispasr.py`, `dictee/src/dictee/engines/ports.py`, `dictee/src/dictee/runner.py`, `dictee/tests/fakes.py`, `dictee/tests/test_app.py`, `dictee/tests/test_engine_crispasr.py`, `dictee/tests/test_runner.py`, `docs/superpowers/specs/2026-10-31-dictee-server-design.md`, `docs/superpowers/specs/2026-11-28-moteurs-audio-design.md`
- Test ajouté à la fin de `dictee/tests/test_engine_crispasr.py`

**Interfaces :**
- Consomme : la fixture `fake_crispasr` (`FakeCrispasr`, compteur `answered` des réponses menées à leur terme, liste `requests`, délai `transcription_delay`), la fixture `crispasr` et l'aide `run(adapter, wav, **kwargs)` de `test_engine_crispasr.py`, et `write_wav` de `conftest`.
- Produit : `CrispasrTranscriber` sans `settled`, `LongLane(max_waiting)` sans paramètre `settled`, `FileTranscriber` sans `settled`.

- [x] **Étape 1 : écrire le test qui échoue, à la fin de `dictee/tests/test_engine_crispasr.py`**

```python
async def test_a_cancelled_whole_request_is_cut_before_the_server_answers(tmp_path, fake_crispasr, crispasr):
    # CrispASR 0.8.56 arrête une réunion quand dictee ferme sa requête : l'annulation doit couper la requête.
    fake_crispasr.transcription_delay = 0.3
    wav = tmp_path / "audio.wav"
    write_wav(wav, 3.0)
    task = asyncio.create_task(run(crispasr, wav, speakers=True))
    await asyncio.sleep(0.1)
    assert [r["path"] for r in fake_crispasr.requests] == ["/v1/audio/transcriptions"]
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0.5)
    assert fake_crispasr.answered == 0
```

- [x] **Étape 2 : vérifier qu'il échoue**

Lancer : `make test ARGS="tests/test_engine_crispasr.py::test_a_cancelled_whole_request_is_cut_before_the_server_answers"`
Attendu : FAIL sur `assert fake_crispasr.answered == 0` (le contournement mène la requête à sa réponse : `1 == 0`).

- [x] **Étape 3 : annuler le commit du contournement en gardant le test**

Lancer : `git stash push -- dictee/tests/test_engine_crispasr.py && git revert --no-commit 87ab547 && git stash pop`
Attendu : aucun conflit ; `git status --short` liste les 11 fichiers ci-dessus, et `git stash list` est vide. En cas de conflit, arrêter et rapporter (`git revert --abort`, puis `git stash pop` si le stash reste).

Puis remettre dans `FakeCrispasr` (`dictee/tests/fakes.py`) le compteur `answered` et le corps de `_serve` qui le compte, tels qu'avant le revert : `87ab547` les avait ajoutés, et le nouveau test en a besoin. `git diff b29880c -- dictee/tests/fakes.py` ne montre ensuite que le retrait de `import anyio`, de `settling` et de `settled`.

- [x] **Étape 4 : vérifier que le test passe**

Lancer la commande de l'étape 2. Attendu : PASS.

- [x] **Étape 5 : lancer toute la suite**

Lancer : `make test`
Attendu : tous les tests passent, sans avertissement nouveau. Noter le nombre de tests.

- [x] **Étape 6 : vérifier qu'il ne reste rien du contournement**

Lancer : `git grep -n -e settled -e _abandoned -e _forget -e _post_whole -e settling -- dictee/src/dictee/engines dictee/src/dictee/runner.py dictee/src/dictee/app.py dictee/tests/fakes.py dictee/tests/test_app.py dictee/tests/test_runner.py dictee/tests/test_engine_crispasr.py`
Attendu : aucune ligne. (`SETTLED_DECISIONS` de `taskstore.py` et `_forget` de `lifecycle.py` existent ailleurs et n'ont rien à voir avec le contournement.)

- [x] **Étape 7 : commit**

```bash
git add -A dictee README.md docs/superpowers/specs/2026-10-31-dictee-server-design.md docs/superpowers/specs/2026-11-28-moteurs-audio-design.md
git commit -F - <<'EOF'
Ferme la requête d'une réunion annulée au lieu de la garder ouverte

CrispASR 0.8.56 s'arrête quand le client raccroche (CrispStrobe/CrispASR#615). Le contournement de 87ab547, qui gardait ouverte la requête d'une réunion annulée et faisait attendre la file des tâches longues, empêchait le serveur de voir ce raccroché : il est annulé. Un test vérifie que la requête d'une réunion annulée est coupée avant la réponse du serveur.

Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01TWBpD3F5wL7qQ3jHpVoPgj
EOF
```

### Tâche 2 : décrire l'arrêt du serveur à l'annulation

**Fichiers :**
- Modifier : `README.md` (paragraphe « L'annulation arrête la tâche partagée… »)
- Modifier : `docs/superpowers/specs/2026-10-31-dictee-server-design.md` (paragraphe « L'annulation arrête la tâche partagée… »)
- Modifier : `docs/superpowers/specs/2026-11-28-moteurs-audio-design.md` (constat « Annulation et moteur »)

**Interfaces :** aucune ; la tâche 1 a remis ces trois textes dans leur état d'avant le 29 novembre.

- [x] **Étape 1 : `README.md`**

Remplacer la phrase `Le serveur CrispASR termine la requête qu'il a déjà reçue : une réunion annulée occupe encore un worker et sa mémoire jusqu'à la fin de son traitement.` par :

`dictee ferme alors la requête qu'il avait envoyée au serveur CrispASR. Depuis la version 0.8.56 de CrispASR, le serveur s'arrête avant le morceau suivant ou avant la séparation des locuteurs et libère son worker ; un morceau ou une séparation des locuteurs déjà commencés vont jusqu'au bout.`

- [x] **Étape 2 : spec du 31 octobre**

Remplacer la phrase `Le serveur CrispASR termine la requête qu'il a déjà reçue : une réunion annulée y occupe encore un worker et sa mémoire jusqu'à la fin de son traitement.` par la même phrase de remplacement qu'à l'étape 1.

- [x] **Étape 3 : constat de la spec du 28 novembre**

Remplacer toute la puce qui commence par `- **Annulation et moteur.**` par :

`- **Annulation et moteur.** L'annulation d'une tâche passe la tâche à \`cancelled\` dans dictee et ferme la requête envoyée au serveur CrispASR. Jusqu'à la version 0.8.55, le serveur ne voyait pas cette fermeture : une réunion annulée occupait un worker et sa mémoire jusqu'au bout, et la PR #28 du 29 novembre 2026 gardait la requête ouverte pour que la réunion suivante attende en file. Depuis la version 0.8.56 (CrispStrobe/CrispASR#615), le serveur vérifie la connexion avant chaque morceau et avant la séparation des locuteurs, puis libère le worker, et ce maintien est retiré. Un morceau ou une séparation des locuteurs déjà commencés vont jusqu'au bout : une réunion lancée pendant la séparation des locuteurs d'une réunion annulée s'ajoute encore à elle dans le serveur.`

(Les accents graves autour de `cancelled` sont de vrais accents graves Markdown dans le fichier.)

- [x] **Étape 4 : vérifier**

Lancer : `git grep -n "termine la requête qu'il a déjà reçue" -- README.md docs/superpowers/specs/` puis `git grep -c "0.8.56" -- README.md docs/superpowers/specs/2026-10-31-dictee-server-design.md docs/superpowers/specs/2026-11-28-moteurs-audio-design.md`
Attendu : la première commande ne rend rien ; la seconde rend au moins 1 pour chacun des trois fichiers. Relire les trois paragraphes modifiés dans leur contexte.

- [x] **Étape 5 : commit**

```bash
git add README.md docs/superpowers/specs/2026-10-31-dictee-server-design.md docs/superpowers/specs/2026-11-28-moteurs-audio-design.md
git commit -F - <<'EOF'
Décrit l'arrêt du serveur CrispASR à l'annulation d'une réunion

Le README, la spec du 31 octobre et le constat « Annulation et moteur » de la spec du 28 novembre disent maintenant que dictee ferme sa requête, que CrispASR 0.8.56 s'arrête au point de contrôle suivant, et qu'un morceau ou une séparation des locuteurs déjà commencés vont jusqu'au bout.

Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01TWBpD3F5wL7qQ3jHpVoPgj
EOF
```

## Après le plan (hors agents, avec l'accord de Geoff à chaque étape)

1. `CRISPASR_VERSION` passée de 0.8.55 à 0.8.56 dans le compose `dictee` de Dokploy, puis redéploiement avec le code actuel de `main` et premiers contrôles de la spec (`/health`, dictée courte, dictée en direct de Dictate).
2. Push de la branche, ouverture de la PR, puis fusion sur `main` par Geoff.
3. Redéploiement du compose, puis contrôle de l'annulation décrit dans la section « Vérification » de la spec.
