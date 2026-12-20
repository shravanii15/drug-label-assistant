from app.extract import clean, pick, sentences


def test_clean_removes_reference_numbers():
    t = "Administer once daily. ( 2.1 , 2.2 ) Watch for bleeding [see Warnings and Precautions (5.2)] in patients."
    out = clean(t)
    assert "2.1" not in out and "see Warnings" not in out
    assert "Administer once daily." in out


def test_sentences_dedupes_highlight_repeats():
    t = "Do not use in pregnancy. Do not use in pregnancy! Take with food every morning."
    assert len(sentences(t)) == 2


def test_every_picked_sentence_is_copied_from_the_label():
    label = ("2 DOSAGE AND ADMINISTRATION The recommended starting dose is 500 mg twice a day with meals. "
             "Increase the dose weekly up to 2000 mg per day. Store at room temperature away from light.")
    out = pick("dose", label)
    assert "500 mg twice a day" in out
    for s in sentences(out):
        assert s.rstrip(".") in clean(label)


def test_empty_section_gives_empty_answer():
    assert pick("use", "") == ""
