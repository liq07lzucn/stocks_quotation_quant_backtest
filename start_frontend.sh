#!/bin/bash
cd "$(dirname "$0")" || exit

if [ "$1" = "--kill" ]; then
  echo "停止端口5173上的旧进程..."
  lsof -ti:5173 | xargs -r kill -9 2> /dev/null
  sleep 1
fi

cd frontend || exit
npm run dev
