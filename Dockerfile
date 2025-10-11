FROM alpine:3.19.1
RUN apk add --no-cache nginx
RUN apk add --no-cache python3 && ln -sf python3 /usr/bin/python
RUN apk add --no-cache openssl
RUN apk update
RUN apk add gcc python3-dev musl-dev linux-headers libffi-dev libc-dev g++ openblas-dev
RUN apk add py-pip

WORKDIR /opt/app
COPY requirements.txt .
RUN python3 -m venv .venv
ENV PATH=".venv/bin:$PATH"
RUN pip install -r requirements.txt && rm -rf ~/.cache/pip
COPY src/ ./src/
COPY config/ ./config/
COPY *.sh *.conf *.py ./
EXPOSE 8443
RUN chmod +x *.sh
ENTRYPOINT ["sh", "./docker-entrypoint.sh"]
