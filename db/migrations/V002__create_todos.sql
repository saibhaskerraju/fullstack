-- Worked example, removed by `task init`: the shape every resource follows
-- (db/CLAUDE.md "Table conventions"). An app replaces it with its own tables.
CREATE TABLE todos (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title text NOT NULL UNIQUE,
    done boolean NOT NULL DEFAULT FALSE,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT todos_title_not_blank CHECK (btrim(title) <> '')
);

CREATE TRIGGER todos_set_updated_at BEFORE UPDATE ON todos
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
