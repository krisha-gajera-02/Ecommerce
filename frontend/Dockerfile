FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# build frontend
RUN npm run build

# serve production build
RUN npm install -g serve

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]