"""ORM models mapped onto tables that Flyway creates.

Import every model module here so ``Base.metadata`` knows all tables; the
schema drift test compares that metadata with the migrated database.
"""

# >>> layer:template
from app.models.todos import Todo

__all__ = ["Todo"]
# <<< layer:template
