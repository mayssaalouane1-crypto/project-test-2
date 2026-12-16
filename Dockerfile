FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY server.js index.html ./
COPY css/ css/
COPY js/ js/

EXPOSE 3000

CMD ["node", "server.js"]
