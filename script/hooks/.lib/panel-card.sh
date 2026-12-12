# shellcheck shell=bash

# script/hooks/.lib/panel-card.sh: Build the panel card in place when it is missing or older than its sources
#
# Sourced by the develop and test pre hooks: the built card is not committed, and Home Assistant reads it at startup.

panel_card="custom_components/airfi_home/frontend/airfi-home-panel-card.js"
if [[ ! -f $panel_card || -n "$(find frontend/src frontend/package.json frontend/package-lock.json -newer "$panel_card" -print -quit)" ]]; then
    script/build --in-place
fi
unset panel_card
