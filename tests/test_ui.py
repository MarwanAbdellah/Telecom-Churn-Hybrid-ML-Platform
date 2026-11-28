from src.core.config import FEATURES
from src.services.ui.tabs.new_prediction import INPUTS


def test_form_has_an_input_for_every_gold_feature():
    # the form filters this list by /model/info, so any selected subset can render
    assert set(INPUTS) == set(FEATURES)
