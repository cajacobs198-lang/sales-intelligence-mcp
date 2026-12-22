# SQLite for local snapshots

A desktop client needs a portable index that works offline. SQLite places source text, provenance and full-text indexes in one file and avoids a separate database service. Rebuilding requires free space for both snapshots. Revisit PostgreSQL if concurrent writers or shared transactional updates become requirements.
