#!/bin/sh

set -e ${DEBUG:+-x}

# Redirect all scripts output + leaving stdout to container payload.
exec 3>&1

ENTRYPOINT_PATH=/aixblock/deploy

uid_entrypoint() {
  if ! whoami 2>/dev/null; then
    if [ -w /etc/passwd ]; then
      echo "aixblock::$(id -u):0:aixblock user:${HOME}:/bin/bash" >>/etc/passwd
    fi
  fi
}

exec_entrypoint() {
  if /usr/bin/find -L "$1" -mindepth 1 -maxdepth 1 -type f -print -quit 2>/dev/null | read v; then
    echo >&3 "$0: Looking for init scripts in $1"
    find "$1" -follow -type f -print | sort -V | while read -r f; do
      case "$f" in
      *.sh)
        if [ -x "$f" ]; then
          echo >&3 "$0: Launching $f"
          "$f"
        else
          # warn on shell scripts without exec bit
          echo >&3 "$0: Ignoring $f, not executable"
        fi
        ;;
      *) echo >&3 "$0: Ignoring $f" ;;
      esac
    done
    if [ -f $OPT_DIR/config_env ]; then
      . $OPT_DIR/config_env
    fi
    echo >&3 "$0: Configuration complete; ready for start up"
    # python3 /aixblock/aixblock_labeltool/manage.py create_superuser_with_password --email admin@wow-ai.com --username admin --password 123321
    # python3 /aixblock/aixblock_labeltool/manage.py create_organization The_title_of_the_organization
    # python3 /aixblock/aixblock_labeltool/manage.py seed_templates
    # python3 /aixblock/aixblock_labeltool/manage.py runsslserver 0.0.0.0:${AXB_PUBLIC_PORT:8081}
  else
    echo >&3 "$0: No init scripts found in $1, skipping configuration"
  fi
}

uid_entrypoint

if [ "$1" = "nginx" ]; then
  exec_entrypoint "$ENTRYPOINT_PATH/nginx/scripts/"
  exec nginx -c /etc/nginx/nginx.conf
elif [ "$1" = "aixblock-uwsgi" ]; then
  exec_entrypoint "$ENTRYPOINT_PATH/docker-entrypoint.d/"
  exec uwsgi --ini /aixblock/deploy/uwsgi.ini
elif [ "$1" = "worker" ]; then
  exec_entrypoint "$ENTRYPOINT_PATH/docker-entrypoint.d/"
  exec "$ENTRYPOINT_PATH/queue-workers.sh"
else
  exec_entrypoint "$ENTRYPOINT_PATH/docker-entrypoint.d/"

  if [ "$NO_QUEUE_WORKER" != "true" ]; then
    $ENTRYPOINT_PATH/queue-workers.sh &
  fi

  exec "$@"
fi
