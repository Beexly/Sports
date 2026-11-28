-- Isolate Gitea tables in dedicated schema so Chatwoot (`public`) and Gitea (`gitea`)
-- never collide inside `gse_ops_hub`.
CREATE SCHEMA IF NOT EXISTS gitea;
