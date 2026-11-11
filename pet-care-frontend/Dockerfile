# Imagen del front PeludOS: build de Angular + nginx sirviendo el resultado.
# El nginx reenvia los prefijos de la API al host que defina API_URL
# (por defecto `api:8000`, el servicio de compose; en la nube se apunta
# al DNS interno del servicio de API).
#
# Levantar: docker compose up -d --build front  (desde pet-care-backend/)

# ---- build ----
FROM node:26-alpine AS build
WORKDIR /app

# primero el lockfile: la capa de deps se cachea mientras no cambien
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npx ng build

# ---- serve ----
FROM nginx:alpine
# la imagen oficial de nginx procesa /etc/nginx/templates/*.template con
# envsubst al arrancar: ${API_URL} toma el valor del entorno del container.
# API_URL es una URL completa (ej: http://api:8000); en la nube, el DNS
# interno del servicio de API.
ENV API_URL=http://api:8000
COPY --from=build /app/dist/pet-care-frontend/browser /usr/share/nginx/html
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 80
