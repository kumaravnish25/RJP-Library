from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class StudentModel(db.Model):
    __tablename__ = 'student_model'

    id = db.Column(db.Integer, primary_key=True)

    student_name = db.Column(db.String(100))
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    gender = db.Column(db.String(10))

    s_number = db.Column(db.String(10))
    p_number = db.Column(db.String(10))
    email = db.Column(db.String(120))

    admission_date = db.Column(db.Date)
    shift = db.Column(db.String(50))
    address = db.Column(db.Text)
    photo = db.Column(db.String(200))

    seat_no = db.Column(db.String(20))
    hall_no = db.Column(db.String(20))

    fees_amount = db.Column(db.Integer)
    fees_paid_date = db.Column(db.Date)

    # joining_date = db.Column(db.Date, nullable=False)
    # monthly_fee = db.Column(db.Integer, nullable=False)

    user_id = db.Column(db.String(50), nullable=True)
    password = db.Column(db.String(50), nullable=True)
    is_active = db.Column(db.Boolean, default=False)

class FeeModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(db.Integer, db.ForeignKey('student_model.id'))
    student = db.relationship('StudentModel', backref='fees')

    amount = db.Column(db.Integer, nullable=False)
    payment_mode = db.Column(db.String(20))  # Cash / UPI / Online
    paid_date = db.Column(db.Date, nullable=False)

    paid_month = db.Column(db.String(7))  # format: YYYY-MM


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


class Shift(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


