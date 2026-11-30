# The web UI: built with Node, served by nginx.
#
# Targets:
#   check    runs the UI checks (theme tokens, language files, types)
#   runtime  nginx with the built files

FROM node:22-alpine AS deps
WORKDIR /ui
COPY ui/package.json ui/package-lock.json ./
RUN npm ci --no-audit --no-fund


FROM deps AS check
COPY ui ./
CMD ["npm", "run", "check"]


FROM deps AS build
COPY ui ./
RUN npm run check && npm run build


FROM nginx:1.27-alpine AS runtime
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
EXPOSE 80
