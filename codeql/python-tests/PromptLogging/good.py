import logging

logger = logging.getLogger(__name__)


def ask(prompt, prompt_id):
    logger.info("asking id=%s size=%s", prompt_id, len(prompt))
