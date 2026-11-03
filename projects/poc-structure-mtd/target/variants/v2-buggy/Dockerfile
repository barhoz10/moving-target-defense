FROM php:8.3-cli-alpine
WORKDIR /app
# v2-buggy ships a public/ tree with an app/ subdir (front controller + handlers
# + store); COPY is recursive so the whole tree (incl. app/) is included.
COPY public/ /app/public/
ENV APP_DB=/tmp/poc_v2-buggy.sqlite
EXPOSE 80
CMD ["php", "-S", "0.0.0.0:80", "-t", "public"]
