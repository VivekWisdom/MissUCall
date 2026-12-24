"""Keep what people say out of the logs."""

import logging


class DropPersonalFields(logging.Filter):
    """LiveKit attaches transcripts to some log lines as `lk.pii.*` fields. Remove them."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key in [k for k in record.__dict__ if k.startswith("lk.pii")]:
            del record.__dict__[key]
        return True


def protect_logs() -> None:
    logger = logging.getLogger("livekit.agents")
    if not any(isinstance(f, DropPersonalFields) for f in logger.filters):
        logger.addFilter(DropPersonalFields())
