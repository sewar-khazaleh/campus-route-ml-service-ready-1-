from app.text import normalize_text


def test_removes_tashkeel_and_tatweel():
    assert normalize_text("مَـكْتَبَة") == "مكتبه"


def test_unifies_arabic_letter_variants():
    # أ إ آ -> ا , ى -> ي , ة -> ه
    assert normalize_text("أريد إلغاء آخر مادة على الشعبة") == "اريد الغاء اخر ماده علي الشعبه"


def test_lowercase_spaces_and_digits():
    assert normalize_text("  WiFi   NOT working  ١٨ ") == "wifi not working 18"
