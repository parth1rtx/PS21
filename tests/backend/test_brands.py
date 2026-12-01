from app.services.brands import (
    detect_brands,
    domain_belongs_to,
    find_login_terms,
    hostname_of,
    url_brand_hints,
)


def test_detects_brand_words():
    assert "PayPal" in detect_brands("Welcome to PayPal. Sign in to PayPal")
    assert detect_brands("PayPal PayPal Microsoft")["PayPal"] == 2


def test_no_brand_in_plain_text():
    assert detect_brands("Sunrise Bakery fresh bread") == {}


def test_real_domain_matches():
    assert domain_belongs_to("PayPal", hostname_of("https://www.paypal.com/signin"))


def test_brand_as_subdomain_of_other_site_is_not_the_brand():
    assert not domain_belongs_to("PayPal", hostname_of("http://paypal.com.evil-site.xyz/x"))
    assert not domain_belongs_to("Microsoft", hostname_of("http://microsoft.com.account-check.xyz"))


def test_url_hints_contains_name():
    assert ("PayPal", "contains_name") in url_brand_hints("paypal-secure-login.xyz")


def test_url_hints_lookalike():
    assert ("PayPal", "lookalike") in url_brand_hints("paypa1.xyz")


def test_real_domain_has_no_hints():
    assert url_brand_hints("www.paypal.com") == []


def test_login_terms():
    assert "password" in find_login_terms("Enter your Password here")