#!/bin/sh
# Allow streaming replication from other containers (pg18-standby).
echo "host replication all all scram-sha-256" >> "$PGDATA/pg_hba.conf"
