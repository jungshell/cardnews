#!/bin/bash
# daily_fetch.py 실행 스크립트

cd "/Volumes/Samsung USB/cardnews_2"
source venv/bin/activate
python daily_fetch.py >> /tmp/daily_fetch_cardnews_2.log 2>&1

