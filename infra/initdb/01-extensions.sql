-- Runs once, when the database is first created.
-- vector: vector search (pgvector). pg_trgm: fuzzy text matching for titles and near-duplicate text.
-- unaccent: accent-insensitive search. Full-text search (tsvector, tsquery) needs no extension.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
