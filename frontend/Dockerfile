FROM node:24-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
COPY public ./public
CMD ["npm","run","dev","--","--host","0.0.0.0"]

