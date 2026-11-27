import os
from datetime import date
from functools import wraps
from urllib.parse import quote_plus

from dotenv import load_dotenv
from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "mysql+pymysql://{u}:{p}@{h}:{port}/{d}?charset=utf8mb4".format(
        u=os.environ["DB_USER"],
        p=quote_plus(os.environ["DB_PASSWORD"]),
        h=os.environ.get("DB_HOST", "127.0.0.1"),
        port=os.environ.get("DB_PORT", "3306"),
        d=os.environ["DB_NAME"],
    )
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

CATEGORIES = ["Ăn uống", "Đi lại", "Học tập", "Nhà ở", "Giải trí", "Khác"]


@app.context_processor
def inject_globals():
    return {"owner": os.environ.get("APP_OWNER", "")}


@app.template_filter("vnd")
def vnd(value):
    return "{:,}".format(int(value or 0)).replace(",", ".") + " đ"


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # chỉ lưu băm


class Expense(db.Model):
    __tablename__ = "expenses"
    id = db.Column(db.Integer, primary_key=True)
    spent_on = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(255))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


with app.app_context():
    db.create_all()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def read_form():
    """Đọc và kiểm tra form chi tiêu. Trả về (dữ liệu, lỗi)."""
    try:
        spent_on = date.fromisoformat(request.form.get("spent_on", ""))
    except ValueError:
        return None, "Ngày không hợp lệ."
    category = request.form.get("category", "")
    amount = request.form.get("amount", "").strip()
    if category not in CATEGORIES:
        return None, "Hãy chọn nhóm chi tiêu."
    if not amount.isdigit() or int(amount) <= 0:
        return None, "Số tiền phải là số nguyên dương."
    return {"spent_on": spent_on, "category": category,
            "amount": int(amount),
            "note": request.form.get("note", "").strip()[:255]}, None


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 6:
            flash("Tên đăng nhập từ 3 ký tự, mật khẩu từ 6 ký tự.", "error")
        elif User.query.filter_by(username=username).first():
            flash("Tên đăng nhập đã tồn tại.", "error")
        else:
            db.session.add(User(username=username,
                                password=generate_password_hash(password)))
            db.session.commit()
            flash("Đăng ký thành công. Hãy đăng nhập.", "ok")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            username=request.form.get("username", "").strip()).first()
        if user and check_password_hash(user.password,
                                        request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("index"))
        flash("Sai tên đăng nhập hoặc mật khẩu.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    uid = session["user_id"]
    items = (Expense.query.filter_by(user_id=uid)
             .order_by(Expense.spent_on.desc(), Expense.id.desc()).all())
    total = (db.session.query(func.coalesce(func.sum(Expense.amount), 0))
             .filter(Expense.user_id == uid).scalar())
    return render_template("index.html", items=items, total=total,
                           categories=CATEGORIES, today=date.today().isoformat())


@app.route("/add", methods=["POST"])
@login_required
def add():
    data, error = read_form()
    if error:
        flash(error, "error")
    else:
        db.session.add(Expense(user_id=session["user_id"], **data))
        db.session.commit()
        flash("Đã thêm khoản chi.", "ok")
    return redirect(url_for("index"))


def own_expense_or_404(expense_id):
    item = db.session.get(Expense, expense_id)
    if item is None or item.user_id != session["user_id"]:
        abort(404)
    return item


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit(expense_id):
    item = own_expense_or_404(expense_id)
    if request.method == "POST":
        data, error = read_form()
        if error:
            flash(error, "error")
        else:
            for key, value in data.items():
                setattr(item, key, value)
            db.session.commit()
            flash("Đã lưu thay đổi.", "ok")
            return redirect(url_for("index"))
    return render_template("edit.html", item=item, categories=CATEGORIES)


@app.route("/delete/<int:expense_id>", methods=["POST"])
@login_required
def delete(expense_id):
    db.session.delete(own_expense_or_404(expense_id))
    db.session.commit()
    flash("Đã xóa khoản chi.", "ok")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
