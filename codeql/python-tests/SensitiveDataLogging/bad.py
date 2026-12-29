import logging

logger = logging.getLogger(__name__)


def sign_in(user, body, access_token):
    logger.info("user %s", user.password)
    logger.info(f"token {access_token}")
    logger.warning("body: " + body["api_key"])
    renamed = user.password
    logger.debug("value", extra={"value": renamed})
    logging.error(access_token)
