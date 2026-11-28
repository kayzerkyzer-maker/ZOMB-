#!/data/data/com.termux/files/usr/bin/bash

set -e

pkg update -y
pkg install -y git python

if [ -d "$HOME/ZOMBI/.git" ]; then
  cd "$HOME/ZOMBI"
  git pull --rebase
else
  rm -rf "$HOME/ZOMBI"
  git clone https://github.com/kayzerkyzer-maker/ZOMB-.git "$HOME/ZOMBI"
  cd "$HOME/ZOMBI"
fi

chmod +x zombi.sh
./zombi.sh
