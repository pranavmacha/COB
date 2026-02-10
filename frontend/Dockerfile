# Frontend Dockerfile
FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application code
COPY . .

EXPOSE 5173

# Run dev server (use npm run build + serve for production)
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
