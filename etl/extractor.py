import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)


def fetch_market_data(api_url: str, timeout: int = 10) -> list[dict[str, Any]]:
    try:
        response = requests.get(api_url, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        logger.warning("API returned error: %s", e)
    except requests.exceptions.ConnectionError:
        logger.warning("Connection to API failed")
    except requests.exceptions.Timeout:
        logger.warning("API request timed out")
    except Exception as e:
        logger.warning("Unexpected error during extraction: %s", e)
    return []
