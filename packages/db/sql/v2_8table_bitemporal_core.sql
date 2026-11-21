-- Locked 8-Table Bitemporal Core Schema (PostgreSQL 17)
-- Enforces strict point-in-time causal visibility and excludes DIAGNOSTIC_REF_CLOSE from features.

CREATE TABLE IF NOT EXISTS public.games_canonical (
  game_id TEXT PRIMARY KEY,
  sport TEXT NOT NULL,
  season INTEGER NOT NULL,
  week INTEGER NOT NULL,
  kickoff_ts TIMESTAMPTZ NOT NULL,
  home_team TEXT NOT NULL,
  away_team TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'SCHEDULED',
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.bitemporal_snapshots (
  snapshot_id BIGSERIAL PRIMARY KEY,
  game_id TEXT NOT NULL REFERENCES public.games_canonical(game_id) ON DELETE CASCADE,
  source_kind TEXT NOT NULL CHECK (source_kind <> 'DIAGNOSTIC_REF_CLOSE'),
  event_valid_ts TIMESTAMPTZ NOT NULL,
  recorded_at_ts TIMESTAMPTZ NOT NULL,
  payload_sha256 CHAR(64) NOT NULL,
  payload JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bitemporal_game_ts
  ON public.bitemporal_snapshots (game_id, event_valid_ts, recorded_at_ts);

CREATE TABLE IF NOT EXISTS public.diagnostic_ref_close_odds (
  ref_id BIGSERIAL PRIMARY KEY,
  game_id TEXT NOT NULL REFERENCES public.games_canonical(game_id) ON DELETE CASCADE,
  source_kind TEXT NOT NULL DEFAULT 'DIAGNOSTIC_REF_CLOSE' CHECK (source_kind = 'DIAGNOSTIC_REF_CLOSE'),
  recorded_at_ts TIMESTAMPTZ NOT NULL,
  book TEXT NOT NULL,
  market_key TEXT NOT NULL,
  payload JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS public.coach_mindset_seals (
  seal_id BIGSERIAL PRIMARY KEY,
  sport TEXT NOT NULL,
  season INTEGER NOT NULL,
  iso_week INTEGER NOT NULL,
  coach_mindset_hash CHAR(64) NOT NULL,
  tau_param DOUBLE PRECISION NOT NULL,
  sealed_at_ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (sport, season, iso_week)
);

CREATE TABLE IF NOT EXISTS public.slate_manifests_r2 (
  manifest_id BIGSERIAL PRIMARY KEY,
  sport TEXT NOT NULL,
  slate_key TEXT NOT NULL,
  r2_object_key TEXT NOT NULL,
  ed25519_sig TEXT NOT NULL,
  payload_sha256 CHAR(64) NOT NULL,
  published_at_ts TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.decision_tickets_ledger (
  decision_id TEXT PRIMARY KEY,
  game_id TEXT NOT NULL REFERENCES public.games_canonical(game_id) ON DELETE CASCADE,
  market_key TEXT NOT NULL,
  model_prob DOUBLE PRECISION NOT NULL,
  confidence_int INTEGER NOT NULL CHECK (confidence_int BETWEEN 0 AND 100),
  ots_digest_hex CHAR(64),
  outcome TEXT NOT NULL DEFAULT 'PENDING',
  settled_at_ts TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS public.entitlements_v2 (
  user_id TEXT PRIMARY KEY,
  email TEXT,
  tier TEXT NOT NULL DEFAULT 'OPEN_FIELD',
  billing_interval TEXT NOT NULL DEFAULT 'month',
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  stripe_customer_id TEXT,
  whop_user_id TEXT,
  current_period_end_ts TIMESTAMPTZ,
  grace_until_ts TIMESTAMPTZ,
  last_event_ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  recent_webhook_ids TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
  discord_sync_state TEXT NOT NULL DEFAULT 'IDLE'
);

CREATE TABLE IF NOT EXISTS public.repo_mutex_leases (
  repo_name TEXT PRIMARY KEY,
  holder_seat TEXT NOT NULL,
  fence_token BIGINT NOT NULL DEFAULT 1,
  expires_at_ts TIMESTAMPTZ NOT NULL
);

CREATE OR REPLACE FUNCTION public.get_bitemporal_state_as_of(
  p_game_id TEXT,
  p_as_of_ts TIMESTAMPTZ
)
RETURNS TABLE (
  snapshot_id BIGINT,
  source_kind TEXT,
  event_valid_ts TIMESTAMPTZ,
  recorded_at_ts TIMESTAMPTZ,
  payload_sha256 CHAR(64),
  payload JSONB
)
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
  v_kickoff TIMESTAMPTZ;
BEGIN
  SELECT kickoff_ts INTO v_kickoff
  FROM public.games_canonical
  WHERE game_id = p_game_id;

  IF v_kickoff IS NULL THEN
    RAISE EXCEPTION 'Unknown game_id: %', p_game_id;
  END IF;

  IF p_as_of_ts > v_kickoff THEN
    RAISE EXCEPTION 'SourceCannotSpeakAsOfError: p_as_of_ts (%) > kickoff_ts (%)', p_as_of_ts, v_kickoff;
  END IF;

  RETURN QUERY
  SELECT
    b.snapshot_id,
    b.source_kind,
    b.event_valid_ts,
    b.recorded_at_ts,
    b.payload_sha256,
    b.payload
  FROM public.bitemporal_snapshots b
  WHERE b.game_id = p_game_id
    AND b.source_kind <> 'DIAGNOSTIC_REF_CLOSE'
    AND b.event_valid_ts <= p_as_of_ts
    AND b.recorded_at_ts <= p_as_of_ts
  ORDER BY b.event_valid_ts DESC, b.recorded_at_ts DESC;
END;
$$;
