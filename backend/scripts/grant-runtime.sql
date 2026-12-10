-- Run as the database owner on the migrated schema. Set login password via psql \password.
\set ON_ERROR_STOP on
SELECT 'CREATE ROLE secure_place_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='secure_place_api') \gexec
GRANT USAGE ON SCHEMA public TO secure_place_api;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO secure_place_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO secure_place_api;
GRANT INSERT, UPDATE ON users, employee_profiles, copasst_meetings, meeting_attendance, meeting_notifications,
    meeting_minutes, trainings, safety_reports, audio_recordings, meeting_transcripts, meeting_summaries,
    safety_inspections, report_notifications TO secure_place_api;
GRANT INSERT, UPDATE, DELETE ON auth_attempts, training_attendance, minutes_tasks TO secure_place_api;
GRANT INSERT ON audit_events, revoked_tokens, meeting_document_revisions, minutes_signing_keys,
    minutes_signatures, revoked_signing_keys, minutes_suggestions, official_minutes TO secure_place_api;
GRANT UPDATE (finalized_by, finalized_at) ON official_minutes TO secure_place_api;
-- SELECT FOR UPDATE on signing keys also requires an UPDATE privilege. The immutable-key
-- trigger rejects changes to these rows.
GRANT UPDATE (registered_at) ON minutes_signing_keys TO secure_place_api;
