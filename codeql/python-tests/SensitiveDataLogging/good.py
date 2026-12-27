import logging

logger = logging.getLogger(__name__)


def sign_in(user, access_token, token_count):
    logger.info("signed in id=%s", user.id)
    logger.info("token length=%s", len(access_token))
    logger.info("used %s tokens", token_count)
    logger.info("password changed id=%s", user.id)
