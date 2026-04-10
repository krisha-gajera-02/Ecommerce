FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3001

ENV PORT=3001
ENV REACT_APP_API_BASE_URL=http://localhost:8000

CMD ["npm", "start"]
