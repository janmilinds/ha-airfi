# shellcheck shell=bash

# script/hooks/test.post.sh: Test the panel card in a headless browser on every full test run
#
# Runs narrowed by pytest arguments leave the card out, as they leave out coverage.

if [[ ${#PYTEST_ARGS[@]} -eq 0 ]]; then
    log_header "Testing the panel card"
    # shellcheck source=script/hooks/.lib/panel-card-browser.sh
    source script/hooks/.lib/panel-card-browser.sh
    npm --prefix frontend test --silent
fi
