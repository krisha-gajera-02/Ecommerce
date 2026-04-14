FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# ARG allows Render to inject REACT_APP_API_BASE_URL at build time
ARG REACT_APP_API_BASE_URL
ENV REACT_APP_API_BASE_URL=$REACT_APP_API_BASE_URL

RUN npm run build
RUN npm install -g serve

EXPOSE 3001

CMD ["serve", "-s", "build", "-l", "3001"]
