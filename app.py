from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///expenses.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    expenses = db.relationship('Expense', backref='user', lazy=True)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    comments = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes - Auth
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        if not username or not email or not password:
            flash('Please fill all fields', 'warning')
            return redirect(url_for('signup'))
        if User.query.filter((User.username==username)|(User.email==email)).first():
            flash('User with that username or email already exists', 'danger')
            return redirect(url_for('signup'))
        hashed = generate_password_hash(password)
        user = User(username=username, email=email, password=hashed)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Account created successfully', 'success')
        return redirect(url_for('index'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Logged in successfully', 'success')
            next_page = request.args.get('next') or url_for('index')
            return redirect(next_page)
        flash('Invalid credentials', 'danger')
        return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('login'))

# Routes - Expenses
@app.route('/')
@login_required
def index():
    q = request.args.get('q','').strip()
    if q:
        expenses = Expense.query.filter(Expense.user_id==current_user.id).filter(
            (Expense.comments.contains(q)) | (Expense.category.contains(q))
        ).order_by(Expense.created_at.desc()).all()
    else:
        expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.created_at.desc()).all()
    return render_template('dashboard.html', expenses=expenses)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        category = request.form['category']
        amount = request.form['amount']
        comments = request.form.get('comments','').strip()
        try:
            amt = float(amount)
        except ValueError:
            flash('Enter a valid amount', 'warning')
            return redirect(url_for('add_expense'))
        exp = Expense(user_id=current_user.id, category=category, amount=amt, comments=comments)
        db.session.add(exp)
        db.session.commit()
        flash('Expense added', 'success')
        return redirect(url_for('index'))
    return render_template('add_expense.html')

@app.route('/edit/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit_expense(expense_id):
    exp = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        exp.category = request.form['category']
        try:
            exp.amount = float(request.form['amount'])
        except ValueError:
            flash('Enter a valid amount', 'warning')
            return redirect(url_for('edit_expense', expense_id=expense_id))
        exp.comments = request.form.get('comments','').strip()
        db.session.commit()
        flash('Expense updated', 'success')
        return redirect(url_for('index'))
    return render_template('edit_expense.html', expense=exp)

@app.route('/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    exp = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    db.session.delete(exp)
    db.session.commit()
    flash('Expense deleted', 'info')
    return redirect(url_for('index'))

# Chart data
@app.route('/chart-data')
@login_required
def chart_data():
    rows = db.session.query(Expense.category, db.func.sum(Expense.amount)).filter(Expense.user_id==current_user.id).group_by(Expense.category).all()
    data = {r[0]: float(r[1]) for r in rows}
    return jsonify(data)

# Utility route to create DB quickly (for first-time use)
@app.route('/init-db')
def init_db():
    db.create_all()
    return 'DB initialized'

if __name__ == '__main__':
    app.run(debug=True)
