# -*- coding: utf-8 -*-
"""从本机打包并上传到服务器（Windows 侧执行）

用法：
  python deploy/upload.py --host 1.2.3.4 --user root --key C:\\path\\id_rsa [--port 22] [--demo]

需要服务器已装 Docker 与 docker compose 插件；脚本会用 scp 传包、ssh 远端解压并执行 deploy.sh。
"""
import argparse
import os
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE = {"__pycache__", ".git", ".venv", "venv", "dist", "node_modules"}


def make_tar(dest):
    with tarfile.open(dest, "w:gz") as tf:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDE]
            for fn in filenames:
                if fn.endswith((".log", ".pyc")) or fn == "qweather.json":
                    continue
                full = os.path.join(dirpath, fn)
                tf.add(full, arcname=os.path.relpath(full, ROOT))
    return dest


def run(cmd):
    print("+", " ".join(cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--user", default="root")
    ap.add_argument("--port", default="22")
    ap.add_argument("--key", default="")
    ap.add_argument("--path", default="/opt/kunes")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()

    tmp = tempfile.mktemp(suffix=".tar.gz")
    print("打包中 ...", tmp)
    make_tar(tmp)
    size = os.path.getsize(tmp) / 1024 / 1024
    print("包大小 %.2f MB" % size)

    target = "%s@%s" % (a.user, a.host)
    base = ["scp", "-P", a.port] + (["-i", a.key] if a.key else [])
    ssh = ["ssh", "-p", a.port] + (["-i", a.key] if a.key else [])

    print("创建远端目录 ...")
    run(ssh + [target, "mkdir -p %s" % a.path])
    print("上传 ...")
    run(base + [tmp, "%s:%s/kunes.tar.gz" % (target, a.path)])
    print("解压并部署 ...")
    run(ssh + [target, "cd %s && tar xzf kunes.tar.gz && rm -f kunes.tar.gz && bash deploy/deploy.sh %s"
               % (a.path, "demo" if a.demo else "")])
    print("完成：http://%s:8080" % a.host)


if __name__ == "__main__":
    main()
