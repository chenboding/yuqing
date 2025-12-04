from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from .models import Setting
from .scraper import fetch_baidu_news

news_bp = Blueprint("news", __name__)


@news_bp.route("/api/news")
@login_required
def api_news():
    q = request.args.get("q", "")
    limit = int(request.args.get("limit", "20") or 20)
    data = fetch_baidu_news(q, limit=limit) if q else []
    return jsonify({"keyword": q, "count": len(data), "items": data})


@news_bp.route("/news", methods=["GET"])
@login_required
def news():
    setting = Setting.query.first()
    q = request.args.get("q", "")
    results = fetch_baidu_news(q, limit=20) if q else []
    return render_template("news.html", setting=setting, keyword=q, results=results)
