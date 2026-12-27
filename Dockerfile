FROM nginxinc/nginx-unprivileged:stable-alpine
COPY app/ /usr/share/nginx/html/
EXPOSE 8080
