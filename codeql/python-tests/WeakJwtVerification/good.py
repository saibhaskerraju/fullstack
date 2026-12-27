import jwt


def read(token, key, data):
    jwt.decode(token, key, algorithms=["RS256"], audience="app")
    data.decode("utf-8")
