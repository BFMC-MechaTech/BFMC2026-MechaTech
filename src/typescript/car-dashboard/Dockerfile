# FROM node:alpine as build
 
# ENV LANG C.UTF-8
 
# WORKDIR /app
 
# COPY . .
# RUN npm install
# RUN npm run build
# CMD ["npm", "run", "start"]
 
# EXPOSE 3000
 
# FROM node:alpine as runner
 
# FROM nginx:stable-alpine
 
# COPY --from=build /.next /usr/share/nginx/html
# COPY --from=build nginx.conf /etc/nginx/conf.d/default.conf
 
# CMD ["nginx", "-g", "daemon off;"]
 
# Development stage for hot-reload
FROM node:alpine as build
 
ENV LANG C.UTF-8
 
WORKDIR /app
 
COPY package*.json ./
RUN npm install
COPY . .
 
EXPOSE 3000
 
CMD ["npm", "run", "dev"]
 