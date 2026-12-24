"""Transcripts must never reach the logs."""

import logging

from missucall.logs import protect_logs


def test_transcript_fields_are_removed(caplog):
    protect_logs()
    logger = logging.getLogger("livekit.agents")
    with caplog.at_level(logging.DEBUG, logger="livekit.agents"):
        logger.propagate = True
        logger.warning("turn", extra={"lk.pii.user_input": "private words", "kept": 1})
    record = caplog.records[-1]
    assert not [key for key in record.__dict__ if key.startswith("lk.pii")]
    assert record.kept == 1
