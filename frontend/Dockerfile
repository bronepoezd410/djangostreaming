FROM node:20
WORKDIR /app
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile --non-interactive
# react-scripts 5.0.1 uses two deprecated webpack-dev-server hooks.
COPY webpack-dev-server.patch ./
RUN patch --batch --fuzz=0 -p0 < webpack-dev-server.patch
COPY . .
CMD ["yarn", "start"]
