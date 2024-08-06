FROM alpine:3.19.1
RUN apk add --no-cache nginx
RUN apk add --no-cache python3 && ln -sf python3 /usr/bin/python
RUN apk add --no-cache openssl
RUN apk update
RUN apk add gcc python3-dev musl-dev linux-headers libffi-dev libc-dev g++ openblas-dev
RUN apk add py-pip

ARG aws_access_key_id
ARG aws_secret_access_key 

ENV AUTHORIZATION_MAP="genaigateway_access_list_dev"
ENV AWS_ACCESS_KEY_ID=$aws_access_key_id
ENV AWS_SECRET_ACCESS_KEY=$aws_secret_access_key

WORKDIR /opt/app
COPY requirements.txt .
RUN python3 -m venv .venv
ENV PATH=".venv/bin:$PATH"
RUN source .venv/bin/activate
#RUN pip install --only-binary=:all: gevent==24.2.1
RUN pip install -r requirements.txt
RUN ls -ltr .venv/bin
RUN echo "lets print working directory contents"
RUN ls -al /opt/app
RUN ls -al /opt/app/.venv/bin
RUN echo "Gunicorn where are you?"
RUN which gunicorn
COPY . .
EXPOSE 8443
RUN chmod +x *.sh
ENTRYPOINT ["sh", "./docker-entrypoint.sh"]
