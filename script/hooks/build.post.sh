# shellcheck shell=bash

# script/hooks/build.post.sh: Bundle the panel card into the build
#
# The card is built from frontend/ rather than committed, so the release ZIP and `script/build --in-place` both get it
# here, in $BUILD_DIR/frontend/. Dependencies are installed only when the lockfile is newer than the last install.

log_step "Building the panel card"
if [[ ! frontend/node_modules/.package-lock.json -nt frontend/package-lock.json ]]; then
    # esbuild finds its platform binary without its install script, so no dependency runs code at install time.
    npm --prefix frontend ci --ignore-scripts --no-audit --no-fund --silent
fi
npm --prefix frontend run --silent build -- --outfile="$BUILD_DIR/frontend/airfi-home-panel-card.js"
