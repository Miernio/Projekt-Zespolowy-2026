import os
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Book, Rating
from forms import RegisterForm, LoginForm
from books_service import search_books

app = Flask(__name__)
app.config['SECRET_KEY'] = 'bardzo_tajemniczy_klucz_2026_zmien_to_na_cos_losowego'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(basedir, "data", "app.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

# Rejestracja i logowanie


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Ten email jest już zajęty.', 'danger')
            return redirect(url_for('register'))
        user = User(email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Rejestracja zakończona sukcesem. Możesz się zalogować.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Zalogowano pomyślnie.', 'success')
            return redirect(url_for('index'))
        flash('Nieprawidłowy email lub hasło.', 'danger')
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Wylogowano.', 'info')
    return redirect(url_for('index'))

# Strona glowna

@app.route('/')
@login_required
def index():
    user_ratings_count = Rating.query.filter_by(user_id=current_user.id).count()

    recommendations = []

    if user_ratings_count > 0:
        user_ratings = (
            db.session.query(Rating, Book)
            .join(Book, Rating.book_id == Book.id)
            .filter(Rating.user_id == current_user.id)
            .order_by(Rating.rating.desc())  
            .all()
        )

        for rating, book in user_ratings:
            recommendations.append({
                'id': book.id,
                'title': book.title,
                'authors': book.authors,
                'genre': book.genre,
                'thumbnail': book.thumbnail,
                'google_average': book.google_average,
                'average_rating': None,
                'user_rating': rating.rating,
                'rating_count': 1                   
            })

    # 2. Popularne książki
    popular_query = (
        db.session.query(
            Book,
            db.func.count(Rating.id).label('count'),
            db.func.avg(Rating.rating).label('avg')
        )
        .join(Rating)
        .group_by(Book.id)
        .order_by(db.desc('count'), db.desc('avg'))
        .limit(12)
        .all()
    )

    popular_books = []
    for book, cnt, avg in popular_query:
        popular_books.append({
            'id': book.id,
            'title': book.title,
            'authors': book.authors,
            'genre': book.genre,
            'thumbnail': book.thumbnail,
            'google_average': book.google_average,
            'average_rating': round(avg, 1) if avg else None,
            'rating_count': cnt
        })

    return render_template(
        'index.html',
        recommendations=recommendations,
        popular_books=popular_books,
        user_ratings_count=user_ratings_count
    )

# Wyszukiwanie i dodawanie książek

@app.route('/search')
@login_required
def search():
    query = request.args.get('q', '').strip()
    results = search_books(query) if query else []
    return render_template('search.html', query=query, results=results)


@app.route('/api/add_book', methods=['POST'])
@login_required
def api_add_book():
    data = request.json
    book_id = data.get('book_id')
    if not book_id:
        return jsonify({'success': False, 'error': 'Brak book_id'}), 400

    if Book.query.get(book_id):
        return jsonify({'success': True, 'message': 'Książka już istnieje'})

    new_book = Book(
        id=book_id,
        title=data.get('title', 'Brak tytułu'),
        authors=data.get('authors'),
        genre=data.get('genre'),
        thumbnail=data.get('thumbnail'),
        google_average=data.get('google_average')
    )
    db.session.add(new_book)
    db.session.commit()

    return jsonify({'success': True, 'book_id': book_id})


@app.route('/api/rate_book', methods=['POST'])
@login_required
def api_rate_book():
    data = request.json
    book_id = data.get('book_id')
    rating = data.get('rating')

    if not book_id or rating is None:
        return jsonify({'success': False, 'error': 'Brak wymaganych pól'}), 400

    if not 1 <= rating <= 10:
        return jsonify({'success': False, 'error': 'Ocena musi być od 1 do 10'}), 400

    rating_obj = Rating.query.filter_by(user_id=current_user.id, book_id=book_id).first()
    if rating_obj:
        rating_obj.rating = rating
        rating_obj.note = data.get('note', rating_obj.note)
    else:
        rating_obj = Rating(
            user_id=current_user.id,
            book_id=book_id,
            rating=rating,
            note=data.get('note', '')
        )
        db.session.add(rating_obj)

    db.session.commit()
    return jsonify({'success': True})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')  # host='0.0.0.0' → dostęp z innych urządzeń w sieci