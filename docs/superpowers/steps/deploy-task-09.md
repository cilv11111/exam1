# Deploy Task 9：Docker 容器化部署

- 规格：第 15 节
- 分支：`feature/deploy-task-9`
- 产出：`backend/Dockerfile`、`frontend/Dockerfile`、`frontend/nginx.conf`、`docker-compose.yml`（扩为三服务）

## Steps

- [ ] S1: 写 `backend/Dockerfile`（python:3.13-slim，只装运行依赖，`uvicorn` 起 8000）
- [ ] S2: 写 `backend/entrypoint.sh`（等 MySQL 可连（重试）再启动）
- [ ] S3: 写 `frontend/Dockerfile`（node:24-alpine 构建 → nginx:alpine 托管 dist）
- [ ] S4: 写 `frontend/nginx.conf`（`/api` 反代 `backend:8000`，**`proxy_buffering off`**、`proxy_read_timeout 300s`、`proxy_http_version 1.1`、清空 `Connection`）
- [ ] S5: 扩写 `docker-compose.yml`：mysql / backend / frontend 三服务；仅 frontend 暴露 8080；backend `env_file: backend/.env`，`DATABASE_URL` 覆盖为 `mysql:3306`
- [ ] S6: `docker compose build` 成功
- [ ] S7: `docker compose up -d`，访问 `http://127.0.0.1:8080` 能登录并发起一次流式对话
- [ ] S8: 验证流式**逐字**出现（不是一次性吐完）——若成块输出说明 `proxy_buffering` 没关
- [ ] S9: 写部署说明到根 `README.md`
- [ ] S10: feature 分支提交

## 陷阱

- `.env` 不进镜像；密钥由 compose 注入
- mysql 不映射宿主端口
- 前端构建期不需要后端可达（纯静态）
- nginx 必须 `proxy_buffering off`，否则 SSE 被攒块
