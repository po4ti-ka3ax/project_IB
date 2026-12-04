#!/bin/sh
pkill -f web_server.py; pkill -f "http.server 8080"
for ns in client fw web lansw ws intsrv; do umount /run/netns/$ns 2>/dev/null; rm -f /run/netns/$ns; done
echo "Стенд разобран"
