# Couverture du groupe live (LIV et RT)

Les cas sont dans `bench/src/cases_live.blood`. Les « test Blood » citent le test Python à transposer (`t_stream` désigne `test_engine_crispasr_stream.py` et `t_live` désigne `test_live.py`).

| Comportement | Cas du banc, ou « test Blood » avec le test d'origine |
|---|---|
| LIV-01 | `LIV-01/ligne-de-commande-par-defaut`, `langue-regionale`, `langue-de-languages`, `langue-indeterminee`, `reglages-de-ligne-de-commande` |
| LIV-02 | `LIV-02/audio-a-8000-hz`, `16000`, `48000`, `96000`, `audio-en-petits-morceaux`. Les octets exacts reçus à 16 kHz : test Blood (`t_stream::test_audio_reaches_the_process_at_16khz`) |
| LIV-03 | `LIV-03/mots-stables-seulement`, `casse-et-ponctuation`, `jamais-retire`, `casse-unicode-et-espaces-insecables` |
| LIV-04 | `LIV-04/fenetre-glissante`, `premier-mot-coupe`, `glissement-trop-court`, `espace-entre-deux-prises-de-parole` |
| LIV-05 | `LIV-05/les-textes-finals-attendent-le-commit`, `RT-11/textes-finals-joints` |
| LIV-06 | `LIV-06/validation-sans-parole`, `deux-validations-avant-que-le-moteur-lise`. Un même `silence` qui clôt deux validations, et le seuil de 1,8 s : test Blood (`t_stream::test_one_silence_closing_two_commits_splits_the_finals`, `test_commit_sends_silence_then_committed`, `test_commit_times_follow_queued_audio`) |
| LIV-07 | `LIV-07/vidage-de-la-prise-en-cours`, `vidage-apres-un-texte-final-non-valide`, `vidage-pendant-une-validation-ouverte`. L'absence de répétition des mots d'une validation ouverte : test Blood (`t_stream::test_clear_after_an_unclosed_commit_does_not_repeat_its_words`) |
| LIV-08 | `LIV-08/troisieme-session-saturee`, `une-place-rendue-apres-chaque-panne`, `la-place-suit-l-audio-et-non-la-connexion`, et les cas `LIV-09` de lancement, joués deux fois avec une place |
| LIV-09 | `LIV-09/modele-absent`, `modele-de-voix-absent`, `binaire-absent`, `ffmpeg-absent`, `le-moteur-s-arrete-avec-succes`, `le-moteur-meurt-pendant-une-validation`, `ligne-de-plus-de-64-kio`. Échec de l'écriture vers ffmpeg : test Blood (`t_stream::test_writer_failure_makes_the_session_unavailable`, `test_an_unexpected_writer_error_makes_the_session_unavailable`) |
| LIV-10 | `LIV-10/au-dela-de-120-s-en-attente`, `un-seul-envoi-de-plus-de-120-s`, `120-s-acceptees-et-validation-jamais-refusee`, `LIV-11/raccroche-moteur-bloque-et-audio-en-attente`. Acceptation après une saturation (la route ferme la session) : test Blood (`t_stream::test_room_comes_back_once_the_writer_catches_up`) |
| LIV-11 | `LIV-11/raccroche-en-pleine-prise-de-parole`, `raccroche-moteur-bloque-et-audio-en-attente`, `raccroche-juste-apres-le-premier-audio`, `fermeture-propre`, `RT-15`. Annulation et exception dans le module : test Blood (`t_stream::test_process_is_killed_when_cancelled`, `test_process_is_killed_when_the_block_raises`) |
| RT-01 | `RT-01/session-creee`, `sous-protocoles-du-navigateur`, `cle-personnelle-et-intention-encodee`, `http-sans-upgrade`, `autres-chemins`, `poignee-de-main-incomplete`, `ping`. Le SDK d'OpenAI n'est pas rejoué (ECA-07) |
| RT-02 | `RT-02/sans-cle`, `mauvaises-cles`, `cle-dans-l-adresse-ou-le-sous-protocole`, `cle-avant-l-intention`, `sans-intention`, `modeles-refuses`, `modeles-acceptes` |
| RT-03 | `RT-03/event-id-du-client`, `messages-qui-ne-sont-pas-des-objets`, `types-inconnus`, `message-fragmente`, `json-tres-imbrique`, `texte-qui-n-est-pas-de-l-utf-8`, `trame-non-masquee`, `opcode-reserve`, `message-trop-grand`, `fermeture-par-le-client-avec-raison` |
| RT-04 | `RT-04/reglages-renvoyes-et-gardes` |
| RT-05 | `RT-05/debits-acceptes`, `langues-annoncees` |
| RT-06 | `RT-06/session-qui-n-est-pas-un-objet`, `format-et-debit`, `langue-refusee`, `mots-cles-et-prompt`, `bornes-du-prompt`, `la-session-reste-inchangee` |
| RT-07 | `RT-07/glossaire-du-compte-et-du-prompt`, `glossaire-par-l-email-d-openwebui`, `sans-compte-pas-de-glossaire`, `prompt-garde-par-une-mise-a-jour-sans-prompt`. La liste des termes reçue par le moteur, sans doublon : test Blood (`t_live::test_the_session_in_force_reaches_the_engine`, `test_prompt_term_already_known_is_not_repeated`), car CrispASR l'ignore |
| RT-08 | `RT-08/detection-de-tour-refusee`. `server_vad` accepté et ses 500 ms : test Blood avec un faux moteur (`t_live::test_server_vad_follows_what_the_engine_can_do`, `test_server_vad_without_a_silence_takes_the_default_one`) |
| RT-09 | `RT-09/audio-refuse`, `audio-avec-un-caractere-non-ascii`, `base64-au-remplissage-excedentaire`, `nombre-impair-non-compte` |
| RT-10 | `RT-10/commits-chaines` |
| RT-11 | `RT-11/duree-arrondie`, `textes-finals-joints`, `deltas-portent-l-item-a-venir`, `glossaire-du-compte` |
| RT-12 | `RT-12/commit-sans-audio`, `reglages-apres-le-debut-de-l-audio` |
| RT-13 | `RT-13/vidage-sans-audio`, `vidage-puis-commit` |
| RT-14 | `RT-14/panne-du-moteur`, `arret-du-programme-en-pleine-session`, `LIV-08`, `LIV-09`, `LIV-10`. `idle_timeout` (30 min) et `audio_too_long` (7200 s) : test Blood (`t_live::test_an_idle_session_is_closed`, `test_audio_over_the_limit_ends_the_session`, `test_the_session_line_says_how_the_session_ended`) |
| RT-15 | `RT-15/le-moteur-ne-s-ouvre-qu-au-premier-audio`, `RT-13/vidage-sans-audio`. Une session par prise de parole quand le moteur n'accepte qu'un commit : test Blood (`t_live::test_engine_sessions_follow_the_turns_as_the_engine_requires`) |
