# 服务器端一键部署脚本（Ubuntu / Debian）
# 用法：sudo bash deploy/deploy.sh [demo]
#   demo  同时启动数据模拟器（演示用）
set -e

MODE="${1:-}"

echo "==> 检查 Docker"
if ! command -v docker >/dev/null 2>&1; then
    echo "安装 Docker ..."
    if ! curl -fsSL https://get.docker.com -o /tmp/get-docker.sh; then
        echo "get.docker.com 不可达，改用 apt 安装 docker.io"
        apt-get install -y docker.io
    else
        sh /tmp/get-docker.sh --mirror Aliyun || sh /tmp/get-docker.sh || apt-get install -y docker.io
    fi
    systemctl enable --now docker
fi
if ! docker compose version >/dev/null 2>&1; then
    echo "安装 docker compose 插件 ..."
    apt-get update && apt-get install -y docker-compose-plugin
fi

echo "==> 配置 Docker 镜像加速（国内服务器拉取 Docker Hub 会超时）"
if [ ! -f /etc/docker/daemon.json ]; then
    mkdir -p /etc/docker
    cat > /etc/docker/daemon.json <<EOF
{
  "registry-mirrors": ["https://docker.1panel.live", "https://docker.1ms.run", "https://docker.m.daocloud.io"],
  "log-driver": "json-file",
  "log-opts": {"max-size": "20m", "max-file": "3"}
}
EOF
    systemctl restart docker || true
    sleep 5
else
    echo "  已有 /etc/docker/daemon.json，跳过"
fi

echo "==> 准备环境变量"
if [ ! -f .env ]; then
    cat > .env <<EOF
PG_PASSWORD=$(head -c 12 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 16)
HYDRO_APP_PASSWORD=Hydro@2026
CENTER_PASSWORD=Center@2026
EMQX_PASSWORD=Kunes@2026
APP_SECRET=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)
QWEATHER_KEY=
QWEATHER_HOST=
EOF
    echo "已生成 .env（请妥善保存）"
fi

echo "==> 构建镜像"
docker compose -f docker-compose.prod.yml build

echo "==> 启动服务"
if [ "$MODE" = "demo" ]; then
    docker compose -f docker-compose.prod.yml --profile demo up -d
else
    docker compose -f docker-compose.prod.yml up -d
fi

echo "==> 等待就绪"
sleep 10
docker compose -f docker-compose.prod.yml ps

IP=$(hostname -I | awk '{print $1}')
echo ""
echo "部署完成："
echo "  Web      http://${IP}:8080   （admin / admin123，请尽快改密码）"
echo "  EMQX     http://${IP}:18083  （admin / ${EMQX_PASSWORD:-Kunes@2026}）"
echo "  MQTT     ${IP}:1883"
echo ""
echo "如需域名 + HTTPS，把 deploy/nginx.conf 放到 /etc/nginx/conf.d/ 并用 certbot 签发证书。"
