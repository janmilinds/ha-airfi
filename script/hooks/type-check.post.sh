# shellcheck shell=bash

# script/hooks/type-check.post.sh: Type-check the integration with mypy in strict mode
#
# The Quality Scale's strict-typing rule is defined by mypy, with the settings in pyproject.toml; Pyright stays on
# basic for the editor.

log_header "Running mypy (strict)"
mypy
