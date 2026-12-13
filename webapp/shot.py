# -*- coding: utf-8 -*-
"""仅为截图用的临时实例：自动以 admin 身份登录，运行在 8081"""
import sys

sys.path.insert(0, r"D:\1.3.9\deepseek-harness\default-workspace\work\kunes_iot\webapp")
from app import app  # noqa: E402


@app.before_request
def auto_login():
    from flask import session
    session["user"] = "admin"
    session["role"] = "admin"
    session["display"] = "系统管理员"


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8081, debug=False, use_reloader=False)
