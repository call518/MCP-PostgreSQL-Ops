#!/bin/sh
# Allow streaming replication from other containers (the pgNN-standby services),
# with the same authentication method the image set for other remote
# connections: md5 up to PostgreSQL 13, scram-sha-256 from 14.
method=$(awk '$1 == "host" && $2 == "all" && $3 == "all" && $4 == "all" { m = $5 } END { print m }' "$PGDATA/pg_hba.conf")
echo "host replication all all ${method:?no 'host all all all' line in pg_hba.conf}" >> "$PGDATA/pg_hba.conf"
