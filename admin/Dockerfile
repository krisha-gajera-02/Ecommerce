FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# ARG allows Render to inject REACT_APP_API_BASE_URL at build time
ARG REACT_APP_API_BASE_URL
ENV REACT_APP_API_BASE_URL=$REACT_APP_API_BASE_URL

EXPOSE 3001

ENV PORT=3001

CMD ["npm", "start"]
