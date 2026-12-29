import os
from os import environ, getenv

A = os.getenv("A")
B = os.environ.get("B")
C = os.environ["C"]
D = getenv("D")
E = environ["E"]
