"""Exact Git SHA-1 review-target identity; not review correctness."""
import re


def fresh(review_sha: str, head_sha: str) -> bool:
    """Return equality for full canonical SHA-1 IDs; reject invalid inputs."""
    for sha in (review_sha, head_sha):
        if type(sha) is not str or re.fullmatch(r"[0-9a-f]{40}", sha) is None:
            raise ValueError("expected a full lowercase Git SHA-1 object ID")
    return review_sha == head_sha
