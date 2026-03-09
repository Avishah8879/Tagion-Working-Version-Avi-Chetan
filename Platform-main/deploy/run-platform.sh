#!/bin/sh
set -e ${DEBUG:+-x}

# Uncomment and modify the following lines as needed
# curl https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo apt-key add -
# DEBIAN_FRONTEND=noninteractive TZ=UTC apt install -y postgresql postgresql-contrib
# /etc/init.d/postgresql start
# sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '@9^xwWA';"
# sudo -u postgres psql -c "CREATE DATABASE platform_v2;"
# sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE platform_v2 TO postgres;"

echo "ADMIN_EMAIL: ${ADMIN_EMAIL} ADMIN_USERNAME:${ADMIN_USERNAME} ADMIN_PASSWORD:${ADMIN_PASSWORD}"

python3 /aixblock/aixblock_labeltool/manage.py migrate

if [ -n "$ADMIN_EMAIL" ] && [ -n "$ADMIN_USERNAME" ] && [ -n "$ADMIN_PASSWORD" ]; then
    python3 /aixblock/aixblock_labeltool/manage.py create_superuser_with_password --email $ADMIN_EMAIL --username $ADMIN_USERNAME --password $ADMIN_PASSWORD
fi

python3 /aixblock/aixblock_labeltool/manage.py create_organization The_title_of_the_organization
python3 /aixblock/aixblock_labeltool/manage.py seed_templates
# POSTGRES_NAME=dev python aixblock_labeltool/manage.py runsslserver 0.0.0.0:${AXB_PUBLIC_PORT:-8081}
# runserver 0.0.0.0:${AXB_PUBLIC_PORT:-8080}
python3 /aixblock/aixblock_labeltool/manage.py runsslserver 0.0.0.0:${AXB_PUBLIC_PORT:-8081} &
SERVER_PID=$!


HAS_INT_SIG=0

handle_int() {
  echo "Caught INT signal. Exiting..."
  HAS_INT_SIG=1
}

trap 'handle_int' INT

PROC_ID=0

echo "Server started with PID: $SERVER_PID"

# Start the worker
while [ $HAS_INT_SIG -eq 0 ]; do
  if test $WORKER_PID -eq 0 || ! ps -p $WORKER_PID > /dev/null; then
    echo "Starting worker..."
    AXB_PUBLIC_PORT=8081 HOST=https://127.0.0.1:8081 python3 /aixblock/aixblock_labeltool/manage.py worker --rate_limit=0 &
    WORKER_PID=$!
    echo "Worker started with PID: $WORKER_PID"
    sleep 30
  fi
  sleep 1
done