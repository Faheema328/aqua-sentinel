from nlp_engine import NLPComplaintExtractor


def test_extract_no_water_entire_street_since_morning():
    res = NLPComplaintExtractor.extract("No water in the whole street since morning")
    assert res["symptom"] == "NO_WATER"
    assert res["incident_family"] == "HYDRAULIC_OUTAGE"
    assert res["scope"] == "ENTIRE_STREET"
    assert res["time_clue"] == "SINCE_MORNING"
    assert res["extraction_method"] == "DETERMINISTIC_NLP_RULES"


def test_extract_low_pressure_single_house():
    res = NLPComplaintExtractor.extract("Very weak flow in my house since yesterday")
    assert res["symptom"] == "LOW_PRESSURE"
    assert res["incident_family"] == "HYDRAULIC_OUTAGE"
    assert res["scope"] == "SINGLE_HOUSE"
    assert res["time_clue"] == "SINCE_YESTERDAY"


def test_extract_contamination_building_complex():
    res = NLPComplaintExtractor.extract("Brown water with foul smell in our apartment building")
    assert res["symptom"] == "CONTAMINATION"
    assert res["incident_family"] == "WATER_QUALITY"
    assert res["scope"] == "SINGLE_HOUSE"


def test_extract_burst_pipe():
    res = NLPComplaintExtractor.extract("Major pipe burst flooding street just now")
    assert res["symptom"] == "BURST_PIPE"
    assert res["incident_family"] == "WATER_QUALITY"
    assert res["time_clue"] == "RECENT"


def test_extract_empty_and_unknown_inputs():
    empty_res = NLPComplaintExtractor.extract("")
    assert empty_res["symptom"] == "UNKNOWN"
    assert empty_res["scope"] == "STREET"
    assert empty_res["time_clue"] == "RECENT"

    generic_water = NLPComplaintExtractor.extract("Something is wrong with the water")
    assert generic_water["symptom"] == "LOW_PRESSURE"
