import os
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from .models import User, Setting, Report
from . import db
from .scraper import fetch_baidu_news

bp = Blueprint("main", __name__)


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash("无权限访问")
            return redirect(url_for("main.dashboard"))
        return func(*args, **kwargs)

    return wrapper


@bp.route("/")
@login_required
def dashboard():
    setting = Setting.query.first()
    latest_report = "暂无最新报告，功能占位"
    return render_template("dashboard.html", setting=setting, latest_report=latest_report)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    setting = Setting.query.first()
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("main.dashboard"))
        flash("用户名或密码错误")
    return render_template("login.html", setting=setting)


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.login"))


@bp.route("/admin/users", methods=["GET", "POST"])
@login_required
@admin_required
def admin_users():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            username = request.form.get("username")
            password = request.form.get("password")
            role = request.form.get("role", "user")
            if not username or not password:
                flash("用户名和密码必填")
            elif User.query.filter_by(username=username).first():
                flash("用户已存在")
            else:
                u = User(username=username, role=role)
                u.set_password(password)
                db.session.add(u)
                db.session.commit()
                flash("创建成功")
        elif action == "delete":
            uid = request.form.get("user_id")
            u = User.query.get(uid)
            if u:
                if u.username == "admin":
                    flash("禁止删除默认管理员")
                else:
                    db.session.delete(u)
                    db.session.commit()
                    flash("已删除")
    users = User.query.all()
    setting = Setting.query.first()
    return render_template("admin_users.html", users=users, setting=setting)


@bp.route("/admin/settings", methods=["GET", "POST"])
@login_required
@admin_required
def admin_settings():
    setting = Setting.query.first()
    if request.method == "POST":
        app_name = request.form.get("app_name") or setting.app_name
        logo = request.files.get("logo")
        logo_path = setting.logo_path
        if logo and logo.filename:
            upload_dir = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
            os.makedirs(upload_dir, exist_ok=True)
            safe_name = os.path.basename(logo.filename)
            fname = "logo_" + safe_name
            fp = os.path.join(upload_dir, fname)
            logo.save(fp)
            logo_path = "/static/uploads/" + fname
        setting.app_name = app_name
        setting.logo_path = logo_path
        db.session.commit()
        flash("设置已更新")
        return redirect(url_for("main.admin_settings"))
    return render_template("admin_settings.html", setting=setting)


@bp.route("/reports", methods=["GET", "POST"])
@login_required
def reports():
    setting = Setting.query.first()
    if request.method == "POST":
        title = request.form.get("title")
        content = request.form.get("content")
        if not title or not content:
            flash("标题和内容不能为空")
        else:
            r = Report(title=title, content=content, author=current_user)
            db.session.add(r)
            db.session.commit()
            flash("报告已生成")
            return redirect(url_for("main.reports"))
    reports = Report.query.order_by(Report.created_at.desc()).all()
    return render_template("reports.html", setting=setting, reports=reports)


@bp.route("/api/news")
@login_required
def api_news():
    q = request.args.get("q", "")
    limit = int(request.args.get("limit", "20") or 20)
    data = fetch_baidu_news(q, limit=limit) if q else []
    return jsonify({"keyword": q, "count": len(data), "items": data})


@bp.route("/news", methods=["GET"])
@login_required
def news():
    setting = Setting.query.first()
    q = request.args.get("q", "")
    results = fetch_baidu_news(q, limit=20) if q else []
    return render_template("news.html", setting=setting, keyword=q, results=results)
