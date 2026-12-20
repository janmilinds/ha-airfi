# shellcheck shell=bash

# script/hooks/.lib/panel-card-deps.sh: Install the panel card's dependencies when the lockfile is newer than the last
# install
#
# Sourced by the build and type-check hooks.

if [[ ! frontend/node_modules/.package-lock.json -nt frontend/package-lock.json ]]; then
    # esbuild finds its platform binary without its install script, so no dependency runs code at install time.
    npm --prefix frontend ci --ignore-scripts --no-audit --no-fund --silent
fi
