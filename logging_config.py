import logging
import os
from logging.config import dictConfig


def setup_logging():
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s %(levelname)s %(name)s: %(message)s"
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
                "level": level,
            }
        },
        "root": {
            "level": level,
            "handlers": ["console"]
        },
    }

    dictConfig(config)


# Convenience getter

def get_logger(name: str = __name__):
    setup_logging()
    return logging.getLogger(name)
