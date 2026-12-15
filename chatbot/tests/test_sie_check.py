from sie_check import sie_formen


def test_sie_mid_sentence():
    assert sie_formen("Bitte melden Sie sich.") == ["Sie"]


def test_ihr_form_at_sentence_start():
    assert sie_formen("Ihre Daten bleiben.") == ["Ihre"]


def test_sentence_start_sie_pronoun_ignored():
    assert sie_formen("Sie sind tagaktiv.") == []
    assert sie_formen("Sie haben einen Stachel.") == []


def test_sentence_start_sie_before_listed_verb():
    assert sie_formen("Sie können das Gerät koppeln.") == ["Sie"]


def test_code_block_ignored():
    assert sie_formen("```\nSie\n```") == []


def test_quote_ignored():
    assert sie_formen("> Bitte melden Sie sich.") == []


def test_du_form_clean():
    assert sie_formen("Melde dich beim Team.") == []


def test_wrapped_line_start_is_mid_sentence():
    assert sie_formen("Bitte nutzen\nSie die App.") == ["Sie"]


def test_pronoun_after_footnote_is_sentence_start():
    assert sie_formen("Das gilt.[^a] Sie richtet sich an alle.") == []


def test_quoted_ui_strings_ignored():
    assert sie_formen("Klicke auf „Senden Sie uns Ihre Daten“.") == []
    assert sie_formen('Klicke auf „Senden Sie uns Ihre Daten".') == []
    assert sie_formen('Es erscheint "Bitte melden Sie sich".') == []
    assert sie_formen("Es erscheint: „Bitte prüfen Sie\nIhre Mails.“") == []


def test_text_outside_quotes_still_flagged():
    assert sie_formen("Klicke auf „Senden“, dann melden Sie sich.") == ["Sie"]
