from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Book(db.Model):
    id = db.Column(db.String(50), primary_key=True)  # Google Books ID
    title = db.Column(db.String(300), nullable=False)
    authors = db.Column(db.String(300))
    genre = db.Column(db.String(200))
    thumbnail = db.Column(db.String(500))
    google_average = db.Column(db.Float)


class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id = db.Column(db.String(50), db.ForeignKey('book.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    note = db.Column(db.Text)

    __table_args__ = (db.UniqueConstraint('user_id', 'book_id', name='user_book_uc'),)