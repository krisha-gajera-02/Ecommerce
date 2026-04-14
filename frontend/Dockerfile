FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# Set deployed backend URL at build time
ARG REACT_APP_API_BASE_URL=https://ecommerce-backend-qp4c.onrender.com
ARG REACT_APP_STRIPE_PUBLISHABLE_KEY=pk_test_51TE4yD6R7l94a6kPhjly69HyueZjiHUsC6qYghxapS7EkfcleKQdckodqfMUJlXQagMqh5P3JSg4Duz9bcPfzkl700uZSWt7yK
ENV REACT_APP_API_BASE_URL=$REACT_APP_API_BASE_URL
ENV REACT_APP_STRIPE_PUBLISHABLE_KEY=$REACT_APP_STRIPE_PUBLISHABLE_KEY

RUN npm run build
RUN npm install -g serve

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]