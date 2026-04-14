FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# Set the deployed backend URL at build time so React bakes it into the bundle
ARG REACT_APP_API_BASE_URL=https://ecommerce-backend-qp4c.onrender.com
ENV REACT_APP_API_BASE_URL=$REACT_APP_API_BASE_URL

RUN npm run build
RUN npm install -g serve

EXPOSE 3001

CMD ["serve", "-s", "build", "-l", "3001"]
