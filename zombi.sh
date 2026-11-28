#!/data/data/com.termux/files/usr/bin/bash

clear
echo -e "\033[1;35mZOMBI - TIKTOK ANALIZ\033[0m"
echo -e "\033[1;96mTelefon icin yerel terminal modu\033[0m"
echo

pkg update -y >/dev/null 2>&1
pkg install -y python >/dev/null 2>&1

cd "$(dirname "$0")" || exit 1
python3 tiktok_analyzer.py
