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
# *.envsh se sourcea antes de envsubst: exporta NGINX_RESOLVER desde
# /etc/resolv.conf para el proxy_pass dinamico del template. El entrypoint
# IGNORA scripts no-ejecutables, asi que el chmod es obligatorio.
COPY docker/05-nginx-resolver.envsh /docker-entrypoint.d/05-nginx-resolver.envsh
RUN chmod +x /docker-entrypoint.d/05-nginx-resolver.envsh
# Fallbacks: si la variable no esta en Railway ni el envsh corre, nginx
# arranca igual con valores validos (resolver valido + dominio publico
# del api) en vez de crashear con el literal "${NGINX_RESOLVER}".
ENV NGINX_RESOLVER=8.8.8.8
ENV API_URL=https://api-production-3b21a.up.railway.app
EXPOSE 80
