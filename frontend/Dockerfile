FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# ARG allows Render to inject REACT_APP_* vars at build time
ARG REACT_APP_API_BASE_URL
ARG REACT_APP_STRIPE_PUBLISHABLE_KEY
ENV REACT_APP_API_BASE_URL=$REACT_APP_API_BASE_URL
ENV REACT_APP_STRIPE_PUBLISHABLE_KEY=$REACT_APP_STRIPE_PUBLISHABLE_KEY

# build frontend
RUN npm run build

# serve production build
RUN npm install -g serve

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]