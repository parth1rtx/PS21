import numpy as np
import pytest
from app.services.logo_match import count_good_matches, logo_matching_available

pytestmark = pytest.mark.skipif(not logo_matching_available(), reason="OpenCV not installed")


def fake_logo():
    rng = np.random.default_rng(1)
    small = (rng.random((20, 20, 3)) * 255).astype(np.uint8)
    return np.kron(small, np.ones((10, 10, 1), dtype=np.uint8))  # 200x200 blocky texture


def test_logo_found_inside_page():
    logo = fake_logo()
    page = np.full((600, 800, 3), 255, dtype=np.uint8)
    page[150:350, 300:500] = logo
    assert count_good_matches(page, logo) >= 15


def test_logo_not_found_in_blank_page():
    page = np.full((600, 800, 3), 255, dtype=np.uint8)
    assert count_good_matches(page, fake_logo()) < 15