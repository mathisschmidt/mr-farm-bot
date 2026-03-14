import logging
import sys


def setup_logger():
    # 1. Define a clean format string
    LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    DATE_FORMAT = "%H:%M:%S"

    # 2. Configure the root logger
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout)]
    )

    # 3. Mute the "noise" from the underlying web server
    # This prevents Uvicorn from flooding your console with every single GET request
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.ERROR)

    # Optional: If you use the 'httpx' library, mute its logs too
    logging.getLogger("httpx").setLevel(logging.WARNING)