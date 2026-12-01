import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None


def logo_matching_available() -> bool:
    return cv2 is not None


def count_good_matches(page_rgb: np.ndarray, logo_rgb: np.ndarray) -> int:
    """Number of ORB feature matches that also agree on one geometric placement (inliers)."""
    if cv2 is None:
        return 0
    orb = cv2.ORB_create(nfeatures=1500)
    g1 = cv2.cvtColor(logo_rgb, cv2.COLOR_RGB2GRAY)
    g2 = cv2.cvtColor(page_rgb, cv2.COLOR_RGB2GRAY)
    k1, d1 = orb.detectAndCompute(g1, None)
    k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
        return 0
    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1, d2, k=2)
    good = [m for p in pairs if len(p) == 2 for m, n in [p] if m.distance < 0.75 * n.distance]
    if len(good) < 8:
        return 0
    src = np.float32([k1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    dst = np.float32([k2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
    return int(mask.sum()) if mask is not None else 0