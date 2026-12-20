# shellcheck shell=bash

# script/hooks/lint.post.sh: Format the panel card's sources with Prettier

# shellcheck source=script/hooks/.lib/panel-card-prettier.sh
source script/hooks/.lib/panel-card-prettier.sh

log_header "Formatting the panel card with Prettier"
./node_modules/.bin/prettier --log-level warn --write "${panel_card_prettier_paths[@]}"
unset panel_card_prettier_paths
