#!/bin/bash

set -e ${DEBUG:+-x}

HAS_INT_SIG=0

handle_int() {
  echo "Caught INT signal. Exiting..."
  HAS_INT_SIG=1
}

trap 'handle_int' INT

PROC_ID=0

while [ $HAS_INT_SIG -eq 0 ]; do
  if test $PROC_ID -eq 0 || ! ps -p $PROC_ID > /dev/null; then
    python3 /aixblock/aixblock_labeltool/manage.py worker --rate_limit=0 &
    PROC_ID=$!
    sleep 30
  fi

  sleep 1
done
