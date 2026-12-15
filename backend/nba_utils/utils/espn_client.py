import time
import requests

# ESPN can reject the default python-requests User-Agent from cloud hosts
ESPN_HEADERS = {'User-Agent': 'Mozilla/5.0'}


class ESPNFetchError(Exception):
    """ESPN could not be reached, as opposed to ESPN returning no data."""


def fetch_espn_json(url: str, params: dict = None, attempts: int = 3, timeout: int = 10) -> dict:
    """GET an ESPN endpoint with retries. Raises ESPNFetchError once every attempt has failed."""
    for attempt in range(1, attempts + 1):
        try:
            resp = requests.get(url, params=params, headers=ESPN_HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as e:
            error = e
            print(f"ESPN fetch attempt {attempt}/{attempts} failed: {e}")
            if attempt < attempts:
                time.sleep(attempt)
    raise ESPNFetchError(str(error))
