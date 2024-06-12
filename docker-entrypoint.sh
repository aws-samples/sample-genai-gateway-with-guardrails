#!/bin/bash

echo "$(date) [$0]: Task Starting"
echo "$(date) [$0]: Working Directory $(pwd)"
ls -l

echo "$(date) [$0]: Auto generating SSL certs"
mkdir -p /opt/app/config
rm -rf /opt/app/config/*.pem

openssl req \
        -x509 \
         -newkey rsa:2048 \
         -keyout /opt/app/config/key.pem \ 
         -out /opt/app/config/cert.pem \
         -days 365 \
         -nodes \
         -subj "/CN=localhost"

ls -l /opt/app/config/*.pem

if [! -f ./htacces]: then
    echo "$(date) [$0]: Generating htpasswd for NGNIX"

export PYTHONPATH=/opt/app/:/opt/app/pylib:/opt/app/src

echo "$(date) [$0]: Starting Gateway service"
cd /opt/app
python serve.py
echo "$(date) [$0]: Task exited"