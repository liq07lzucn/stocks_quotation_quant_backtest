#!/bin/bash
set -exuo pipefail
mkdir -p /data/mongodb/{data,conf}
# docker-compose up -d

docker run -d \
  -p 27017:27017 \
  --name mongodb \
  -v /data/mongodb/data:/data/db \
  -e MONGODB_INITDB_ROOT_USERNAME=user \
  -e MONGODB_INITDB_ROOT_PASSWORD=pass \
  mongo:latest
# yay mongodb-compass
# -v ./mongo.conf:/etc/mongodb/mongo.conf
# mongo:latest --config /etc/mongodb/mongo.conf
docker run -d --name mongo-express -p 8081:8081 --link mongodb:mongo mongo-express:latest
