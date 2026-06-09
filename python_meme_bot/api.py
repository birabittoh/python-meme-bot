import logging
from io import BytesIO
from typing import Any

import requests
from PIL import Image, UnidentifiedImageError

max_tries = 5
supported_file_types = [".jpg", ".jpeg", ".png"]
endpoint = "https://api.waifu.im"


class APIException(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return f"Error {self.status_code}: {self.message}"


class WaifuImClient:
    def __init__(self, base_url: str = endpoint, timeout: int = 20):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    def get_random_waifu(self, nsfw: bool = False) -> dict[str, Any]:
        response = self.session.get(
            f"{self.base_url}/images",
            params={
                "IsNsfw": "True" if nsfw else "False",
                "IncludedTags": "waifu",
                "OrderBy": "Random",
                "PageSize": 1,
            },
            timeout=self.timeout,
        )

        try:
            content = response.json()
        except requests.JSONDecodeError as e:
            raise APIException(response.status_code, "API response was not valid JSON") from e

        if response.status_code != requests.codes.ok:
            raise APIException(response.status_code, _error_message(content))

        try:
            return content["items"][0]
        except (KeyError, IndexError) as e:
            raise APIException(response.status_code, "API response did not include an image") from e

    def download_image(self, url: str) -> Image.Image:
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return Image.open(BytesIO(response.content))


def _error_message(content: Any) -> str:
    if not isinstance(content, dict):
        return "Unknown API error"
    return content.get("detail") or content.get("title") or content.get("message") or "Unknown API error"


def _valid_extension(fname: str):
    for t in supported_file_types:
        if fname.lower().endswith(t):
            return True
    return False


def get_random_image(nsfw=False):
    count = 0
    client = WaifuImClient()
    while count < max_tries:
        url = None
        try:
            image_data = client.get_random_waifu(nsfw)
            url = image_data["url"]
            extension = image_data.get("extension", "")
            if not _valid_extension(extension) and not _valid_extension(url):
                raise AssertionError

            image = client.download_image(url)
            return image, url

        except (KeyError, AssertionError, APIException, requests.RequestException):
            logging.warning("Can't display image.")
        except UnidentifiedImageError:
            logging.warning("Unidentified image: " + str(url))

        count += 1
        logging.warning(f"Try #{count} failed.\n")
    logging.error(f"Reached {count} tries. Giving up.")
    return None, None
