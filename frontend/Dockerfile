# SPA React + Vite. Alvos:
#   dev  -> servidor Vite com hot reload (docker-compose.yml)
#   prod -> build estático servido por nginx (docker-compose.prod.yml)

FROM node:22-alpine AS deps

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci


FROM deps AS dev

COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]


FROM deps AS build

# O Vite embute esta URL no bundle; ela precisa ser alcançável pelo NAVEGADOR do usuário.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=${VITE_API_URL}
COPY . .
RUN npm run build


FROM nginx:1.27-alpine AS prod

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
