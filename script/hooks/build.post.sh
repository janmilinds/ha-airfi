# shellcheck shell=bash

# script/hooks/build.post.sh: Bundle the panel card into the build
#
# The card is built from frontend/ rather than committed, so the release ZIP and `script/build --in-place` both get it
# here, in $BUILD_DIR/frontend/.

log_step "Building the panel card"
# shellcheck source=script/hooks/.lib/panel-card-deps.sh
source script/hooks/.lib/panel-card-deps.sh
npm --prefix frontend run --silent build -- --outfile="$BUILD_DIR/frontend/airfi-home-panel-card.js"
