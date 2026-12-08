from lahja_eval.normalize import normalize


def test_alef_hamza_forms_fold():
    assert normalize("أحمد إلى آمن ٱلله") == normalize("احمد الى امن الله")


def test_taa_marbuta_and_alef_maqsura_fold():
    assert normalize("مدرسة") == normalize("مدرسه")
    assert normalize("على") == normalize("علي")


def test_hamza_on_waw_and_yaa_fold():
    assert normalize("مسؤول") == normalize("مسوول")
    assert normalize("رئيس") == normalize("رييس")


def test_tashkeel_and_tatweel_removed():
    assert normalize("مُسَاعِدٌ آلِيّ") == normalize("مساعد الي")
    assert normalize("شـــكرا") == "شكرا"


def test_digits_fold():
    assert normalize("٤٥٠ ريال") == "450 ريال"
    assert normalize("۱۲۳") == "123"


def test_case_and_whitespace():
    assert normalize("  Refund   DONE\n") == "refund done"
