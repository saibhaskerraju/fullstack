import logging

logger = logging.getLogger(__name__)


def ask(prompt, request):
    logger.info("asking: %s", prompt)
    text = f"user said {request.user_message}"
    logger.info(text)
