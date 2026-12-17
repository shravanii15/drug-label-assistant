from ingest import build_candidates as B


def test_salt_words_are_removed_from_the_end_only():
    assert B.base_name("NALTREXONE HYDROCHLORIDE") == "naltrexone"
    assert B.base_name("AMLODIPINE BESYLATE") == "amlodipine"
    assert B.base_name("FOLIC ACID") == "folic acid"
    assert B.base_name("SODIUM") == "sodium"  # never reduce a name to nothing


def test_combinations_and_non_drugs_are_dropped():
    assert B.is_combination("GLYBURIDE, METFORMIN") and B.is_combination("A / B")
    assert not B.is_combination("METFORMIN HYDROCHLORIDE")
    assert B.is_excluded("OXYGEN") and B.is_excluded("FLUDEOXYGLUCOSE F18") and B.is_excluded("TECHNETIUM TC 99M")
    assert not B.is_excluded("SUMATRIPTAN SUCCINATE")


def test_select_merges_salt_forms_applies_minimum_and_skips_existing():
    counts = {"NALTREXONE": 2, "NALTREXONE HYDROCHLORIDE": 4, "WARFARIN SODIUM": 30, "TINY": 3,
              "GLYBURIDE, METFORMIN": 50, "OXYGEN": 99}
    got = B.select(counts, existing={"warfarin"}, minimum=5)
    assert got == [("naltrexone", 6)]


def test_bare_ions_forms_and_odd_names_do_not_become_drugs():
    assert B.base_name("DOXYCYCLINE HYCLATE") == "doxycycline"
    assert B.base_name("METOPROLOL SUCCINATE ER TABLETS") == "metoprolol"
    assert B.is_excluded("LIDOCAINE 5%") and B.is_excluded("ADALIMUMAB-BWWD") and B.is_excluded("I.V. FAT EMULSION")
    got = B.select({"POTASSIUM CHLORIDE": 90, "CALCIUM CARBONATE": 80, "WARFARIN SODIUM": 7}, existing=set(), minimum=5)
    assert got == [("warfarin", 7)]
