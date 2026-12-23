FROM node:24-alpine AS build

WORKDIR /app

RUN corepack enable

# minimumReleaseAge 与 onlyBuiltDependencies 在容器内用环境变量传入最稳；
# esbuild 的 postinstall 必须放行，否则 vite 无法构建。
ENV PNPM_CONFIG_MINIMUM_RELEASE_AGE=0 \
    PNPM_CONFIG_ONLY_BUILT_DEPENDENCIES=esbuild

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --no-frozen-lockfile --dangerously-allow-all-builds

COPY . .
RUN pnpm build

FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
