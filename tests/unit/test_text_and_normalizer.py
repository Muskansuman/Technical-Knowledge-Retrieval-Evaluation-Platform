from retrieval_platform.common.text import extract_identifiers, is_identifier, sha256_text, slugify, tokenize
from retrieval_platform.ingestion.normalizer import normalize_code, normalize_inline


def test_tokenize_keeps_identifiers_whole_and_split():
    toks = tokenize("Alarm ALM-1007 and %PM-4-ERR_DISABLE")
    assert "alm-1007" in toks and "alm" in toks and "1007" in toks
    assert "%pm-4-err_disable" in toks and "err" in toks and "disable" in toks


def test_tokenize_drops_stopwords_and_stems_plain_words_only():
    toks = tokenize("The routers are dropping packets on ifOutDiscards")
    assert "the" not in toks and "are" not in toks
    assert "router" in toks and "dropp" in toks and "packet" in toks
    # Alphabetic tokens get the same light suffix stripping in queries and documents, so
    # 'ifOutDiscards' and 'ifOutDiscard' match each other.
    assert "ifoutdiscard" in toks and tokenize("ifOutDiscard") == ["ifoutdiscard"]


def test_identifier_detection():
    assert is_identifier("ALM-1007") and is_identifier("%LINK-3-UPDOWN") and is_identifier("bgp.local_as")
    assert not is_identifier("router")
    assert set(extract_identifiers("got NO_PROPOSAL_CHOSEN then ALM-2003")) == {"NO_PROPOSAL_CHOSEN", "ALM-2003"}


def test_normalize_inline_ligatures_hyphen_join_and_spaces():
    assert normalize_inline("The R500 classiﬁes alarms") == "The R500 classifies alarms"
    assert normalize_inline("port goes err-\ndisabled after ALM-\n1007") == "port goes err-disabled after ALM-1007"
    assert normalize_inline("wrapped\nline   text") == "wrapped line text"
    assert normalize_inline("soft­hyphen") == "softhyphen"


def test_normalize_code_preserves_layout():
    code = "line1  \n    indented\n"
    assert normalize_code(code) == "line1\n    indented"


def test_slug_and_hash_are_stable():
    assert slugify("Authentication Failures (802.1X and RADIUS)") == "authentication-failures-802-1x-and-radius"
    assert sha256_text("abc") == sha256_text("abc") != sha256_text("abd")
