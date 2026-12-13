# 巩乃斯河水文测报系统 —— 生产部署镜像（不依赖 Debian apt 源）
FROM python:3.12-slim

ENV TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY webapp/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --timeout 60 --retries 3 \
        -i https://pypi.tuna.tsinghua.edu.cn/simple \
        -r /app/requirements.txt

COPY . /app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/login', timeout=3).status==200 else 1)"

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:8080", "--timeout", "120", "webapp.app:app"]
