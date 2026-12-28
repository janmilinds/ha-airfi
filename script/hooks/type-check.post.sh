# shellcheck shell=bash

# script/hooks/type-check.post.sh: Type-check the integration with mypy in strict mode, the simulator with
# Pyright, and the panel card with tsc
#
# The Quality Scale's strict-typing rule is defined by mypy, with the settings in pyproject.toml; Pyright stays on
# basic for the editor.

log_header "Running mypy (strict)"
mypy

log_header "Type-checking the simulator"
pyright script/airfi-simulator.py

log_header "Type-checking the panel card"
# shellcheck source=script/hooks/.lib/panel-card-deps.sh
source script/hooks/.lib/panel-card-deps.sh
npm --prefix frontend run --silent check
