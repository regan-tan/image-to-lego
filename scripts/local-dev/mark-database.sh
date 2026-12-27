#!/bin/sh
set -eu
psql -X -v ON_ERROR_STOP=1 -U supabase_admin -d postgres -v marker="$ITL_DB_MARKER" <<'SQL'
CREATE SCHEMA local_development;
CREATE TABLE local_development.marker (id text PRIMARY KEY);
INSERT INTO local_development.marker VALUES (:'marker');
SQL
