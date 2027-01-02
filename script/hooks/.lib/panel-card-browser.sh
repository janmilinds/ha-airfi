# shellcheck shell=bash

# script/hooks/.lib/panel-card-browser.sh: Install the panel card's dependencies and the browser its tests run in
#
# Sourced by the test hook. Only the headless Chromium is fetched, once, and no system library: the dev container's
# update-content hook installs them, and where one is missing Playwright names the command that adds it.

# shellcheck source=script/hooks/.lib/panel-card-deps.sh
source script/hooks/.lib/panel-card-deps.sh
npm --prefix frontend exec --no -- playwright install --only-shell chromium
