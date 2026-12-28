# Couverture du groupe transcription (TRX, FMT, SSE)

| Comportement | Cas du banc, ou « test Blood » avec le test d'origine |
|---|---|
| TRX-01 | `TRX-01/*` (modèles, casse, `diarized_json` forcé, sans modèle, envois mp3 et ogg) |
| TRX-02 | `TRX-02/{json,text,srt,vtt,verbose-json}`, `TRX-01/diarized-json-sur-clean` |
| TRX-03 | `TRX-03/*` (inconnu, casse, vide, champ répété, priorités entre erreurs, champs autour du fichier, fichier absent) |
| TRX-04 | `TRX-04/*` |
| TRX-05 | `TRX-05/refusees` |
| TRX-06 | `TRX-06/*`. Le fait qu'aucun texte partiel ne soit demandé ne se voit pas avec CrispASR : test Blood (`test_partials_are_asked_of_the_engine_only_by_a_stream_that_shows_them`). |
| TRX-07 | `TRX-07/*` pour le glossaire de la correction et de la reformulation. CrispASR ne reçoit aucun terme : test Blood pour les termes donnés au moteur (`test_user_glossary_becomes_engine_phrases`, `test_prompt_completes_the_user_glossary`). |
| TRX-08 | `TRX-08/*` |
| TRX-09 | `TRX-09/*`, `SSE-04/morceaux-vides` |
| TRX-10 | `TRX-10/sans-personne` |
| TRX-11 | `TRX-11/*` |
| TRX-12 | `TRX-12/*`, `SSE-09/silence-*` |
| TRX-13 | `TRX-13/champs-ignores` |
| TRX-14 | `TRX-14/file-des-longues`, `TRX-14/seuil-exclu` |
| TRX-15 | `TRX-15/client-qui-raccroche`, `TRX-15/background` |
| FMT-01 | `FMT-01/*` |
| FMT-02 | `FMT-02/*` |
| FMT-03 | `FMT-03/*` |
| FMT-04 | `FMT-04/*` |
| FMT-05 | `FMT-05/srt-avec-personnes`, `FMT-01/srt` |
| FMT-06 | `FMT-06/*`. Le cas des mots sans personne avec des segments ne peut pas venir du moteur, car dictee étiquette tous les mots : test Blood (`test_srt_has_no_prefix_when_the_words_carry_no_speaker`). |
| FMT-07 | `FMT-07/*` |
| FMT-08 | `FMT-08/*`, `TRX-11/*` |
| FMT-09 | `FMT-09/*` (ECA-07 : le message est comparé, sans le SDK) |
| FMT-10 | `FMT-10/*` |
| FMT-11 | `FMT-11/diarized-json` |
| FMT-12 | `FMT-12/*` |
| FMT-13 | `FMT-13/*` |
| FMT-14 | `FMT-14/regroupement` |
| FMT-15 | test Blood (`test_segments_need_words_that_have_a_speaker`) |
| SSE-01 | `SSE-01/echappements` |
| SSE-02 | `SSE-02/*`, et tout le groupe SSE (aucun `[DONE]`) |
| SSE-03 | `SSE-03/un-delta-par-phrase` sans texte partiel. Avec des textes partiels : test Blood (`test_stream_sends_a_delta_per_partial_then_the_rest_of_the_final`, `test_stream_puts_one_space_between_two_items_whatever_the_partials_begin_with`, `test_stream_sends_nothing_more_when_the_partials_already_say_the_whole_final`). |
| SSE-04 | `SSE-04/morceaux-vides` pour les espaces. La contradiction demande des textes partiels : test Blood (`test_stream_sends_nothing_more_when_the_final_does_not_start_with_the_partials`, `test_stream_ignores_empty_items_and_empty_partials`, `test_log_line_counts_the_items_whose_final_text_does_not_extend_what_was_sent`). |
| SSE-05 | `SSE-05/glossaire` sans texte partiel. Après des partiels : test Blood (`test_stream_sends_the_end_of_a_sentence_whose_variant_already_left_in_a_delta`). |
| SSE-06 | `SSE-06/*`. L'absence de demande de texte partiel : test Blood (`test_stream_with_clean_keeps_its_single_delta_whatever_the_engine_sends_on_the_way`, `test_stream_with_speakers_sends_the_partials_before_the_segments`). |
| SSE-07 | `SSE-07/ouvre-avant-la-fin` (première phrase finale). Au premier texte partiel : test Blood (`test_stream_opens_with_the_first_partial_not_the_first_final`). |
| SSE-08 | `SSE-08/*`. L'erreur imprévue, avant ou après le premier delta : test Blood (`test_unexpected_error_is_a_500_that_leaks_nothing`). |
| SSE-09 | `SSE-09/*` |
| SSE-10 | `SSE-10/*` |
