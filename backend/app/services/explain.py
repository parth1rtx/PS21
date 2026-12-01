import pandas as pd

FEATURE_LABELS = {
    "url_length": "length of the scored text",
    "host_length": "hostname length",
    "path_length": "path length",
    "query_length": "query length",
    "num_dots_host": "dots in the hostname",
    "num_hyphens_host": "hyphens in the hostname",
    "num_digits_host": "digits in the hostname",
    "digit_ratio_host": "share of digits in the hostname",
    "num_subdomains": "number of subdomain levels",
    "host_is_ip": "hostname is a raw IP address",
    "has_at_symbol": "contains '@'",
    "has_port": "has an explicit port",
    "num_percent_encoded": "percent-encoded characters",
    "has_punycode": "uses punycode (xn--)",
    "host_entropy": "randomness of the hostname",
    "path_depth": "path depth",
    "num_query_params": "query parameters",
    "suspicious_token_count": "account-related words (login, verify...)",
    "is_shortener": "is a link shortener",
    "tld_length": "length of the top-level domain",
    "longest_host_label": "longest hostname part",
}


def lightgbm_drivers(model, X: pd.DataFrame, k: int = 3):
    """Top features that pushed this prediction's RAW score toward phishing.

    Returns [(feature, value, contribution)]. Contributions are exact tree SHAP values in
    log-odds, computed before calibration. Other model types return an empty list.
    """
    if not hasattr(model, "booster_"):
        return []
    contrib = model.predict(X.iloc[[0]], pred_contrib=True)[0]
    rows = [(name, float(X.iloc[0][name]), float(c))
            for name, c in zip(X.columns, contrib[:-1])]  # last value is the baseline
    rows.sort(key=lambda r: -r[2])
    return [r for r in rows[:k] if r[2] > 0]