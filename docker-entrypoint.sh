#!/bin/bash

echo "$(date) [$0]: Task Starting"
echo "$(date) [$0]: Working Directory $(pwd)"
ls -l

echo "$(date) [$0]: Auto generating SSL certs"
mkdir -p /opt/app/config
rm -rf /opt/app/config/*.pem

openssl req -x509 -newkey rsa:2048 -keyout /opt/app/config/key.pem -out /opt/app/config/cert.pem -days 365 -nodes -subj "/C=US/ST=California/L=San Francisco/O=Example Company/OU=IT Department/CN=localhost"


ls -l /opt/app/config/*

# if [! -f ./htacces]; then
#     echo "$(date) [$0]: Generating htpasswd for NGNIX"
#fi
echo "$(date) [$0]: Activating virtual environment"
source .venv/bin/activate
echo "Setting up PYTHONPATH"
export PYTHONPATH=/opt/app/:/opt/app/pylib:/opt/app/src:/opt/app/.venv/bin
echo "Below are the installed packages"
pip freeze
echo "Current working directory: $(pwd)"
which gunicorn
echo "$(date) [$0]: Running diagnostic test"
python test_import.py
echo "$(date) [$0]: Starting Gateway service"
cd /opt/app
python serve.py
echo "$(date) [$0]: Task exited"
