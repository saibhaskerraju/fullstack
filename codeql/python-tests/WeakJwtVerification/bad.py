import jwt
from jwt import decode


def read(token, key):
    jwt.decode(token, key, audience="app")
    jwt.decode(token, key, algorithms=["RS256"])
    options = {"verify_signature": False}
    jwt.decode(token, key, algorithms=["RS256"], audience="app", options=options)
    decode(token, key, algorithms=["RS256"], audience="app", options={"verify_exp": False})
