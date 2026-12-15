#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
cat logs9/jobs10.txt | xargs -P 18 -d '\n' -I{} bash -c 'j="{}"; IFS="|" read -r ENVV ARGS OUT <<< "$j"; env $ENVV python hueco9p.py $ARGS > logs9/$OUT.txt 2>&1'
echo FIN > logs9/FIN10
