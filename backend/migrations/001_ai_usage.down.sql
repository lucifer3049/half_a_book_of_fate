-- Deletes every usage record: back up first (README.md).
DROP TABLE ai_usage;
REVOKE SELECT ON schema_migrations FROM hbof_app;
