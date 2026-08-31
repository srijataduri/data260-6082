# Use the lightweight Nginx web server.
FROM nginx:alpine

# Remove the default Nginx web page.
RUN rm -rf /usr/share/nginx/html/*

# Copy only the HTML and JavaScript application files.
COPY web_application/ /usr/share/nginx/html/

# Document the container's HTTP port.
EXPOSE 80

# Start Nginx and keep it running in the foreground.
CMD ["nginx", "-g", "daemon off;"]