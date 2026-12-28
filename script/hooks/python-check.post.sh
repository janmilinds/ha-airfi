# shellcheck shell=bash

# script/hooks/python-check.post.sh: Check the simulator, which lies outside the directories script/python-check covers

log_header "Checking the simulator"
ruff format script/airfi-simulator.py --check
ruff check script/airfi-simulator.py
