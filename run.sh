#!/bin/bash
# run.sh
docker exec -e PYTHONPATH=/usr/local/app -it netbox-automation-nb-engine-1 python /usr/local/app/src/main.py