#!/bin/bash
mkdir -p /code/logs
touch /code/logs/gunicorn.log
touch /code/logs/gunicorn-access.log
tail -n 0 -f /code/logs/gunicorn*.log 
exec gunicorn --preload --bind :9090 --workers 1 --threads 2 --timeout 0 --log-level=info --log-file=/code/logs/gunicorn.log _wsgi:app
"$@"