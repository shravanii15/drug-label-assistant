from ingest.fetch_brands import candidate_brands, display_name, is_single_ingredient


def test_generic_name_forms_and_strengths_are_not_brands():
    counts = [("Atorvastatin Calcium", 90), ("ATORVASTATIN CALCIUM", 111), ("Atorvastatin Calcium 10 mg", 4),
              ("Atorvastatn", 2), ("Lipitor", 1)]
    assert candidate_brands("atorvastatin", counts) == [("Lipitor", 1)]


def test_dosage_form_words_are_not_brands():
    counts = [("Metformin Hydrochloride Oral Solution", 4), ("Glumetza", 1), ("Metformin ER", 5)]
    assert [t for t, _ in candidate_brands("metformin", counts)] == ["Glumetza"]


def test_duplicates_ignoring_case_are_kept_once():
    counts = [("ZOLOFT", 3), ("Zoloft", 1)]
    assert candidate_brands("sertraline", counts) == [("ZOLOFT", 3)]


def test_single_ingredient_brand_kept_and_combination_dropped():
    assert is_single_ingredient("metformin", ["METFORMIN HYDROCHLORIDE"])
    assert not is_single_ingredient("metformin", ["EMPAGLIFLOZIN", "METFORMIN HYDROCHLORIDE"])
    assert not is_single_ingredient("metformin", [])


def test_all_caps_brand_names_are_title_cased_but_mixed_case_is_left_alone():
    assert display_name("COZAAR") == "Cozaar"
    assert display_name("Synjardy XR") == "Synjardy XR"
