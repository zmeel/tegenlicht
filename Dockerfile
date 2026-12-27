FROM node:22-alpine
ENV NODE_ENV=production
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY server/ server/
COPY app/ app/
USER node
EXPOSE 8080
CMD ["node", "server/server.js"]
