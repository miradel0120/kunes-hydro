#!/usr/bin/env bash
# 腾讯云/阿里云轻量服务器一键部署（Ubuntu / Debian）
# 用法（在服务器 SSH 或网页终端里执行）：
#   curl -fsSL https://raw.githubusercontent.com/miradel0120/kunes-hydro/main/deploy/bootstrap.sh | bash
# 带演示数据：
#   curl -fsSL .../bootstrap.sh | bash -s -- demo
set -e

MODE="${1:-}"
REPO="${REPO:-https://github.com/miradel0120/kunes-hydro.git}"
DIR="${DIR:-/opt/kunes}"
PROXY="${PROXY:-https://ghproxy.net/}"

echo "==> 安装基础工具"
if command -v apt-get >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y >/dev/null 2>&1 || true
    apt-get install -y git curl ca-certificates >/dev/null 2>&1 || true
fi

echo "==> 获取代码"
if [ -d "$DIR/.git" ]; then
    cd "$DIR" && git pull --ff-only || true
else
    rm -rf "$DIR"; mkdir -p "$(dirname "$DIR")"
    if ! git clone --depth 1 "$REPO" "$DIR" 2>/dev/null; then
        echo "GitHub 直连失败，改用镜像 ..."
        git clone --depth 1 "${PROXY}${REPO}" "$DIR"
    fi
fi
cd "$DIR"

echo "==> 部署"
bash deploy/deploy.sh $MODE
