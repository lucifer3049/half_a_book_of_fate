-- 003 T015 (data-model §3): one row per call to an AI provider, numbers and codes only.
-- MUST NOT hold a question, an answer, a chart, an IP address or a consent.
CREATE TABLE ai_usage (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL,
    -- Calendar month in Asia/Taipei, YYYY-MM.
    month text NOT NULL CHECK (month ~ '^\d{4}-\d{2}$'),
    provider text NOT NULL,
    model text NOT NULL,
    prompt_version text NOT NULL,
    purpose text NOT NULL CHECK (purpose IN ('question', 'report', 'review')),
    status text NOT NULL
        CHECK (status IN ('reserved', 'settled', 'uncertain', 'released')),
    -- Millionths of a US dollar.
    reserved_microusd bigint NOT NULL CHECK (reserved_microusd >= 0),
    actual_microusd bigint NOT NULL DEFAULT 0 CHECK (actual_microusd >= 0),
    input_tokens integer CHECK (input_tokens >= 0),
    output_tokens integer CHECK (output_tokens >= 0),
    duration_ms integer CHECK (duration_ms >= 0),
    -- A code, never text.
    outcome text CHECK (outcome ~ '^[a-z_]{1,40}$')
);

CREATE INDEX ai_usage_month_idx ON ai_usage (month);

-- The runtime account can write records but not delete them or change the structure.
GRANT SELECT, INSERT, UPDATE ON ai_usage TO hbof_app;
GRANT SELECT ON schema_migrations TO hbof_app;
