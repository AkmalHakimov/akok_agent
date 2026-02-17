FROM node:20-alpine AS base
WORKDIR /app

COPY frontend/package.json /app/package.json
RUN npm install

COPY frontend /app

RUN npm run build

EXPOSE 3000
CMD ["npm", "run", "start"]
