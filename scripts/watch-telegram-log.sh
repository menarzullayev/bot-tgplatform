#!/usr/bin/env bash
# BotFather / WebView log kuzatuvchi
LOG="${HOME}/.local/share/TelegramDesktop/log.txt"
echo "Kuzatilmoqda: $LOG"
echo "BotFather oching: @BotFather → My bots → bot nomi"
echo "---"
tail -f "$LOG" | grep --line-buffered -iE 'WebView|BotWebView|WEBFILE|crash|Panel|Export|webkit|Error binding|Could not parse|Could not initialize'
