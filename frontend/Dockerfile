FROM nginx:alpine

# Copy the frontend file
COPY index.html /usr/share/nginx/html/index.template.html

# Expose port 80
EXPOSE 80

# Replace BACKEND_URL in index.html and start nginx
CMD ["/bin/sh", "-c", "envsubst '${BACKEND_URL}' < /usr/share/nginx/html/index.template.html > /usr/share/nginx/html/index.html && nginx -g 'daemon off;'"]
