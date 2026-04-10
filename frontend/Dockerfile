FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3000

ENV REACT_APP_API_BASE_URL=http://localhost:8000
ENV REACT_APP_STRIPE_PUBLISHABLE_KEY=pk_test_51TEnnF73TZaqcPJhMoXn3XugJNtcRUaeJpjNUmsfQBhwo7UPdpTkbcIKknoKJhh7149MzHH1YOi9BV2xboSJPxYD0034VJNlJo

CMD ["npm", "start"]
