# shellcheck shell=bash

# script/hooks/python.post.sh: Format and lint the simulator, which lies outside the directories script/python covers

log_header "Formatting and linting the simulator"
ruff format script/airfi-simulator.py
ruff check script/airfi-simulator.py --fix
