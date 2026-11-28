import requests

FETCH_TIMEOUT = 5  # seconds


class ProfileFetchError(Exception):
    """The remote server could not be reached or returned something unusable."""


def fetch_profile(url: str) -> dict:
    try:
        response = requests.get(url, timeout=FETCH_TIMEOUT)
    except requests.exceptions.Timeout:
        raise ProfileFetchError("Request to the remote server timed out") from None
    except requests.exceptions.ConnectionError:
        raise ProfileFetchError("Could not connect to the remote server") from None
    except requests.exceptions.RequestException:
        raise ProfileFetchError("Request to the remote server failed") from None

    if response.status_code >= 400:
        raise ProfileFetchError(f"Remote server returned HTTP {response.status_code}")

    try:
        return response.json()
    except ValueError:
        raise ProfileFetchError("Remote response was not valid JSON") from None
