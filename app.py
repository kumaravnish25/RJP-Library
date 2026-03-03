
import os
from flask import Flask, render_template, request, jsonify, redirect, session, flash, url_for
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime


from models import db, StudentModel, Admin, FeeModel   # ✅ import from models

app = Flask(__name__)
app.secret_key = "rjp_library_super_secret_key_2026"

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:kunal%4025@localhost/rjp_library'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db.init_app(app)   # ✅ ONLY THIS


def auto_allocate_seat(shift):
    halls = {
        "Hall-1": 24,
        "Hall-2": 30,
        "Hall-3": 32
    }

    for hall, max_seats in halls.items():

        # iss hall + shift me already used seats nikaalo
        used_seats = db.session.query(StudentModel.seat_no).filter_by(
            hall_no=hall,
            shift=shift
        ).all()

        used_seats = [int(s[0]) for s in used_seats if s[0]]

        # 1 se max tak free seat dhundo
        for seat in range(1, max_seats + 1):
            if seat not in used_seats:
                return hall, str(seat).zfill(2)

    # agar sab full
    return None, None




with app.app_context():
    db.create_all()

from werkzeug.security import generate_password_hash
from models import Admin
with app.app_context():
    if not Admin.query.first():
        admin = Admin(
            username="kadmin",
            password=generate_password_hash("kunal@25")
        )
        db.session.add(admin)
        db.session.commit()


# HOME
@app.route('/')
def home():
    return render_template('home.html')

# Student Register
@app.route('/student-register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        photo = request.files['photo']
        filename = None

        if photo:
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    
        student = StudentModel(
            student_name=request.form['student_name'],
            father_name=request.form['father_name'],
            mother_name=request.form['mother_name'],
            gender=request.form['gender'],
            s_number=request.form['s_number'],
            p_number=request.form['p_number'],
            email=request.form['email'],
            admission_date=datetime.strptime(
                request.form['admission_date'], "%Y-%m-%d"
                ).date(),
            shift=request.form['shift'],
            address=request.form['address'],
            photo=filename
        )

        db.session.add(student)
        db.session.commit()

        return render_template(
            'student_register.html',
            success=True,
            name=student.student_name
        )

    return render_template('student_register.html')

@app.route('/admin-students')
def admin_students():
    students = StudentModel.query.all()
    return render_template('admin_students.html', students=students)

# ACTIVATE / CREATE LOGIN
@app.route('/admin/create-login/<int:id>', methods=['POST'])
def create_login(id):
    if 'admin_id' not in session:
        return redirect('/admin-login')

    student = StudentModel.query.get_or_404(id)

    student.user_id = request.form['user_id']
    student.password = request.form['password']
    student.is_active = True

    db.session.commit()
    return redirect('/admin-students')


# DEACTIVATE
@app.route('/admin-deactivate-student/<int:id>')
def admin_deactivate_student(id):
    if 'admin_id' not in session:
        return redirect('/admin-login')

    student = StudentModel.query.get_or_404(id)
    student.is_active = False

    db.session.commit()
    return redirect('/admin-students')


@app.route('/student-login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']

        student = StudentModel.query.filter_by(
            user_id=user_id,
            password=password,
            is_active=True
        ).first()

        if student:
            session['student_id'] = student.id
            return redirect('/student-profile')
        else:
            return render_template('student_login.html', error=True)

    return render_template('student_login.html')


@app.route('/student-profile')
def student_profile():
    if 'student_id' not in session:
        return redirect('/student-login')

    student = StudentModel.query.get_or_404(session['student_id'])

    # 🔥 Get this student's payment history
    payments = FeeModel.query.filter_by(
        student_id=student.id
    ).order_by(FeeModel.paid_date.desc()).all()

    return render_template(
        'student_profile.html',
        student=student,
        payments=payments
    )

@app.route('/student-logout')
def student_logout():
    session.pop('student_id', None)
    return redirect('/')




# Admin Work

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        admin = Admin.query.filter_by(username=username).first()

        if admin and check_password_hash(admin.password, password):
            session['admin_id'] = admin.id
            return redirect('/admin-dashboard')
        else:
            flash('Invalid Admin Credentials')

    return render_template('admin_login.html')

@app.route('/admin-dashboard')
def admin_dashboard():

    seat_error = request.args.get("seat_error")
    success = request.args.get("success")


    if 'admin_id' not in session:
        return redirect('/admin-login')

    students = StudentModel.query.all()
    return render_template('admin_dashboard.html', students=students, seat_error=seat_error, success=success)


@app.route('/admin-logout')
def admin_logout():
    session.pop('admin_id', None)
    return redirect('/')



from datetime import datetime

# SHIFT LOGIC
def get_blocked_shifts(shift_name):
    shift_map = {
        "Morning": ["Morning"],
        "Afternoon": ["Afternoon"],
        "Evening": ["Evening"],
        "Full Day": ["Morning", "Afternoon", "Evening"],
        "Morning & Afternoon": ["Morning", "Afternoon"],
        "Afternoon & Evening": ["Afternoon", "Evening"],
        "Morning & Evening": ["Morning", "Evening"],
    }
    return shift_map.get(shift_name, [])


# 👉 EDIT PAGE
@app.route("/admin/edit-student/<int:id>")
def edit_student(id):
    student = StudentModel.get(id)
    return render_template("admin_update_student.html", student=student, id=id)

@app.route("/admin/update-student/<int:id>", methods=["POST"])
def update_student(id):

    student = StudentModel.query.get_or_404(id)

    new_shift = request.form.get("shift")
    new_hall  = request.form.get("hall_no")
    new_seat  = request.form.get("seat_no")

    # 🔥 conflict check
    students = StudentModel.query.filter(
        StudentModel.id != id,
        StudentModel.hall_no == new_hall,
        StudentModel.seat_no == new_seat
    ).all()

    for s in students:
        if set(get_blocked_shifts(s.shift)) & set(get_blocked_shifts(new_shift)):
            return redirect(url_for("admin_dashboard", seat_error=1))

    # ✅ update student
    student.shift = new_shift
    student.hall_no = new_hall
    student.seat_no = new_seat

    db.session.commit()

    return redirect(url_for("admin_dashboard", success=1))


@app.route("/get-available-seats/<shift>/<hall>/<int:student_id>")
def get_available_seats(shift, hall, student_id):

    students = StudentModel.query.filter(
        StudentModel.id != student_id,
        StudentModel.hall_no == hall
    ).all()

    taken_seats = set()

    for s in students:
        if set(get_blocked_shifts(shift)) & set(get_blocked_shifts(s.shift)):
            taken_seats.add(int(s.seat_no))

    total_seats = 30
    available = [s for s in range(1, total_seats + 1) if s not in taken_seats]

    return {"available_seats": available}



#Seat-Details 


@app.route("/seat-details")
def seat_details():

    selected_shift = request.args.get("shift", "Morning")

    halls = {
        "Hall-1": 24,
        "Hall-2": 30,
        "Hall-3": 32
    }

    students = StudentModel.query.all()

    seat_map = {}

    for s in students:

        print("DB SHIFT:", s.student_name, "|", s.shift)

        if not s.hall_no or not s.seat_no:
            continue

        student_shift = (s.shift or "").strip().lower()
        current_shift = selected_shift.lower()

        print("Comparing:", student_shift, "with", current_shift)

        if student_shift == current_shift or student_shift == "full day":
            print("MATCHED:", s.student_name)
            seat_map[(s.hall_no.strip(), int(s.seat_no))] = s

    return render_template(
        "admin_seat_details.html",
        halls=halls,
        seat_map=seat_map,
        selected_shift=selected_shift
    )


@app.route('/admin/edit-student/<int:id>')
def edit_student_page(id):
    student = StudentModel.query.get_or_404(id)
    return render_template('admin_update_student.html', student=student)


@app.route('/admin-delete-student/<int:id>')
def admin_delete_student(id):
    if 'admin_id' not in session:
        return redirect('/admin-login')

    s = StudentModel.query.get_or_404(id)
    db.session.delete(s)
    db.session.commit()
    return redirect('/admin-dashboard')



#Fee Details:

@app.route("/admin/add-payment", methods=["POST"])
def add_payment():

    student_id = request.form.get("student_id")
    month_fee = request.form.get("month_fee")  # format: YYYY-MM

    existing_payment = FeeModel.query.filter_by(
        student_id=student_id,
        paid_month=month_fee
    ).first()

    new_payment = FeeModel(
        student_id=student_id,
        amount=request.form.get("total_amount"),
        payment_mode=request.form.get("payment_mode"),
        paid_date=datetime.strptime(
            request.form.get("paid_date"),
            "%Y-%m-%d"
        ).date(),
        paid_month=month_fee
    )

    db.session.add(new_payment)
    db.session.commit()

    return redirect(url_for("payment_details"))


@app.route("/payment-details")
def payment_details():

    students = StudentModel.query.all()

    payments = FeeModel.query.order_by(
        FeeModel.paid_date.desc()
    ).all()

    return render_template(
        "admin_payment_details.html",
        students=students,
        payments=payments
    )


# Due Fee

from datetime import datetime
from dateutil.relativedelta import relativedelta

@app.route("/due-fee")
def fees_due_list():

    current_date = datetime.now().date()

    shift_fees = {
        "Morning": 399,
        "Afternoon": 499,
        "Evening": 399,
        "Full Day": 1199
    }

    students = StudentModel.query.all()
    due_students = []

    for student in students:

        if not student.admission_date:
            continue

        admission_date = student.admission_date
        admission_day = admission_date.day

        months_diff = (
            (current_date.year - admission_date.year) * 12 +
            (current_date.month - admission_date.month)
        )

        if current_date.day < admission_day:
            months_diff -= 1

        if months_diff < 0:
            months_diff = 0

        expected_months = []
        temp_date = admission_date.replace(day=1)

        for i in range(months_diff + 1):
            expected_months.append(
                (temp_date + relativedelta(months=i)).strftime("%Y-%m")
            )

        payments = FeeModel.query.filter_by(student_id=student.id).all()
        paid_months = [f.paid_month for f in payments]

        unpaid_months = [m for m in expected_months if m not in paid_months]

        if unpaid_months:

            monthly_fee = shift_fees.get(student.shift, 0)
            total_due = monthly_fee * len(unpaid_months)

            last_payment = FeeModel.query.filter_by(
                student_id=student.id
            ).order_by(FeeModel.paid_date.desc()).first()

            # 🔥 Format Last Paid Month
            if last_payment and last_payment.paid_month:
                try:
                    date_obj = datetime.strptime(last_payment.paid_month, "%Y-%m")
                    formatted_last_paid = date_obj.strftime("%d-%b-%Y")
                except:
                    formatted_last_paid = last_payment.paid_month
            else:
                formatted_last_paid = "Never"

            due_students.append({
                "student": student,
                "shift": student.shift,
                "seat": student.seat_no,
                "hall": student.hall_no,
                "unpaid_months": unpaid_months,
                "due_amount": total_due,
                "last_paid": formatted_last_paid
            })

    return render_template(
        "due_fee_list.html",
        due_students=due_students
    )


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)