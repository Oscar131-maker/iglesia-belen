FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# nginx sirve el build estatico y proxifica /api/v1 hacia el backend.
# La imagen oficial de nginx sustituye ${API_URL} en los templates con
# envsubst al arrancar (solo vars de entorno existentes; las vars de
# nginx como $host quedan intactas).
FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
ENV API_URL=http://localhost:8000
EXPOSE 80
