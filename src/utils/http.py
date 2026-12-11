"""Shared HTTP session for the data.gov.my endpoints.

The open-data servers occasionally return 502/503 under load, so requests
are retried with backoff instead of failing the whole pipeline.
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT_SECONDS = 120


def make_session() -> requests.Session:
    retry = Retry(
        total=4,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "grocery-price-intelligence (github.com/imben03)"
    return session
