FROM node:18-alpine

WORKDIR /app

COPY infrastructure/fabric/gateway/package.json ./
RUN npm install --omit=dev

COPY infrastructure/fabric/gateway/server.js ./

EXPOSE 3001
CMD ["node", "server.js"]
