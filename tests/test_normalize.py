from pmkb.normalize import clean_ocr_text, normalize_arabic_search, split_sentences, strip_tashkeel


def test_normalize_hamza_and_ta_marbuta():
    assert normalize_arabic_search("الحَبَّةُ السَّوْدَاءُ") == "الحبه السودا"
    assert normalize_arabic_search("الحبة السوداء") == normalize_arabic_search("الحبه السودا")
    assert normalize_arabic_search("إبراهيم") == normalize_arabic_search("ابراهيم")
    assert normalize_arabic_search("مُسْتَشْفَى") == "مستشفي"


def test_normalize_digits_and_tatweel():
    assert normalize_arabic_search("سورة النور: ٦١") == "سوره النور 61"
    assert normalize_arabic_search("العـــــسل") == "العسل"


def test_strip_tashkeel_keeps_letters():
    assert strip_tashkeel("الْحَمْدُ لِلَّهِ") == "الحمد لله"


def test_clean_ocr_text_keeps_content():
    raw = "  «صَدَقَ اللهُ» \u200b  \n\n\n\nواللهُ أعلمُ  \n 56  "
    out = clean_ocr_text(raw)
    assert "«صَدَقَ اللهُ»" in out
    assert "\u200b" not in out
    assert "\n\n\n" not in out


def test_split_sentences_arabic_punct():
    s = "قال تعالى: ﴿إِنَّا أَعْطَيْنَاكَ الْكَوْثَرَ﴾ [الكوثر: ١]. ثم قال: «صَدَقَ اللهُ»؛ وهو صحيح."
    parts = split_sentences(s)
    assert len(parts) >= 2
    assert any("الكوثر" in p for p in parts)
