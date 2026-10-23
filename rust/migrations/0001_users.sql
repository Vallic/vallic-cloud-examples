-- Compiled into the binary by sqlx::migrate!, and applied by `bin/server
-- migrate` as a deploy step: the machine that runs it has no cargo.
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE
);
