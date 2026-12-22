"""Round 66 P0b: a directory collision explains the tags that caused it."""
from dataclasses import replace

import pytest

from core.errand import config, sweep
from core.errand.config_model import Quantity
from core.primitives.errors import HeimdallError


def clash(quantities, chosen=None):
    errand = config.load("Demo/jets")
    configuration = replace(errand.pick("single"), vary=list(quantities), plot_points=[], chosen=chosen or {})
    errand = replace(errand, quantities=quantities)
    with pytest.raises(HeimdallError) as caught:
        sweep.points(errand, configuration)
    return caught.value


@pytest.mark.parametrize("quantity, explanation", [
    (Quantity("ss", [0, 1.0, 1], tags=["zero", "1", "1"]),
     'ss: values 2 (1.0) and 3 (1) both tag as "1"'),
    (Quantity("ss", ["a b", "a-b"]),
     'ss: values 1 (\'a b\') and 2 (\'a-b\') both tag as "a-b"'),
])
def test_a_clash_names_the_quantity_values_and_tag(quantity, explanation):
    error = clash({"ss": quantity})
    assert explanation in error.message
    assert "2 points would share 1 names" in error.message
    assert "distinct tags" in error.hint and "ss" in error.hint


def test_only_chosen_values_are_reported_and_all_colliding_quantities_are_named():
    error = clash({"ss": Quantity("ss", [0, 1, 2], tags=["x", "x", "x"]),
                   "qq": Quantity("qq", [3, 4], tags=["q", "q"])}, {"ss": [1, 2]})
    assert "ss: values 2 (1) and 3 (2)" in error.message
    assert "qq: values 1 (3) and 2 (4)" in error.message
    assert "ss: values 1" not in error.message
    assert "4 points would share 1 names" in error.message


def test_joined_tags_show_only_the_first_three_colliding_names():
    error = clash({"a": Quantity("a", [1, 2], tags=["a", "a_b"]),
                   "b": Quantity("b", [1, 2], tags=["b_c", "c"]),
                   "c": Quantity("c", list(range(5)))})
    assert "a_b_c_0, a_b_c_1, a_b_c_2" in error.message
    assert "… and 2 more" in error.message
    assert "a_b_c_3" not in error.message
    assert "10 points would share 5 names" in error.message


def test_reserved_names_keep_their_existing_error():
    error = clash({"a": Quantity("a", [1], tags=["plots"])})
    assert error.message == "a point is named 'plots', which is where the configuration's pages live"
    assert "plots, pre, post, cluster are reserved" in error.hint
