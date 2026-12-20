# shellcheck shell=bash

# script/hooks/lint-check.post.sh: Check the panel card's formatting with Prettier

# shellcheck source=script/hooks/.lib/panel-card-prettier.sh
source script/hooks/.lib/panel-card-prettier.sh

log_header "Checking the panel card's formatting with Prettier"
./node_modules/.bin/prettier --check "${panel_card_prettier_paths[@]}"
unset panel_card_prettier_paths
