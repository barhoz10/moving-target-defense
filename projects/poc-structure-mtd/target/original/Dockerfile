FROM php:8.3-cli-alpine
WORKDIR /app
COPY public/ /app/public/
ENV APP_DB=/tmp/poc_original.sqlite
EXPOSE 80
CMD ["php", "-S", "0.0.0.0:80", "-t", "public"]
