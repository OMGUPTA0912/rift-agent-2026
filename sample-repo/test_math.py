import math_lib

def test_add():
    # This will fail because math_lib.add is currently returning a - b
    assert math_lib.add(2, 3) == 5

def test_multiply():
    assert math_lib.multiply(2, 3) == 6
