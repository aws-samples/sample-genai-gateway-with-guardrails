FROM alpine:3.14
RUN apk add --no-cache nginx
RUN apk add --no-cache python3 && ln -sf python3 /usr/bin/python
RUN apk add --no-cache openssl
RUN apk update
RUN apk add gcc python3-dev musl-dev linux-headers libffi-dev libc-dev g++ openblas-dev
RUN apk add py-pip

ENV AUTHORIZATION_MAP="genaigateway_access_list_dev"

WORKDIR /opt/app
COPY requirements.txt .
RUN python3 -m venv .venv
ENV PATH=".venv/bin:$PATH"
RUN source .venv/bin/activate
#RUN pip install --only-binary=:all: gevent==24.2.1
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8443
RUN chmod +x *.sh
ENTRYPOINT ["sh", "./docker-entrypoint.sh"]
