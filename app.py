from flask import Flask, render_template, request, redirect, url_for, session, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from models import db, Student, Attendance, Admin
from werkzeug.security import check_password_hash
from datetime import datetime, date, timedelta
import os
import numpy as np
import cv2
import insightface
from insightface.app import FaceAnalysis

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

has_initialized = False

@app.before_request
def initialize_db_once():
    global has_initialized
    if not has_initialized:
        with app.app_context():
            db.create_all()
        has_initialized = True

face_analyzer = FaceAnalysis(name='buffalo_l')
face_analyzer.prepare(ctx_id=0)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/student/dashboard')
def student_dashboard():
    return render_template('student_dashboard.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        reg_number = request.form['reg_no']
        student = Student(name=name, reg_number=reg_number)
        db.session.add(student)
        db.session.commit()
        session['reg_number'] = reg_number
        return redirect(url_for('register_face'))
    return render_template('register.html')

@app.route('/register_face', methods=['GET'])
def register_face():
    return render_template('register_face.html')

@app.route('/upload_face', methods=['POST'])
def upload_face():
    if 'reg_number' not in session:
        return jsonify({'message': 'Session expired or missing reg number.'}), 400
    reg_number = session['reg_number']
    file = request.files['image']
    img_array = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    faces = face_analyzer.get(img)
    if not faces:
        return jsonify({'message': 'No face detected. Try again.'}), 400
    face = faces[0]
    embedding = face.embedding
    os.makedirs('embeddings', exist_ok=True)
    np.save(f'embeddings/{reg_number}.npy', embedding)
    os.makedirs('faces', exist_ok=True)
    x1, y1, x2, y2 = face.bbox.astype(int)
    cropped = img[y1:y2, x1:x2]
    cv2.imwrite(f'faces/{reg_number}.jpg', cropped)
    return jsonify({'status': 'success', 'message': f'Face registered for:{reg_number}'})

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    if request.method == 'GET':
        return render_template('attendance.html')
    file = request.files['image']
    img_array = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    faces = face_analyzer.get(img)
    if not faces:
        return jsonify({'status': 'error', 'message': 'No face detected. Try again.'}), 400
    embedding = faces[0].embedding
    threshold = 0.5
    for fname in os.listdir('embeddings'):
        if fname.endswith('.npy'):
            reg_no = fname[:-4]
            stored = np.load(os.path.join('embeddings', fname))
            sim = np.dot(embedding, stored) / (np.linalg.norm(embedding) * np.linalg.norm(stored))
            if sim > threshold:
                attendance = Attendance(reg_number=reg_no, timestamp=datetime.now())
                db.session.add(attendance)
                db.session.commit()
                return jsonify({'status': 'success', 'message': f'✅ Attendance taken for:{reg_no}'})
    return jsonify({'status': 'fail', 'message': '❌ Face not recognized.'}), 401

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('admin_login.html', error='Invalid username or password.')
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    total_students = Student.query.count()
    today = date.today()
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day + timedelta(days=1)
    present_today = Attendance.query.filter(Attendance.timestamp >= start_of_day, Attendance.timestamp < end_of_day).count()
    absent_today = total_students - present_today
    students = Student.query.all()
    recent_logs = Attendance.query.order_by(Attendance.timestamp.desc()).limit(10).all()
    return render_template('admin_dashboard.html', total_students=total_students, present_today=present_today, absent_today=absent_today, students=students, recent_logs=recent_logs)

@app.route('/admin/user-management')
def user_management():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    students = Student.query.all()
    return render_template('user_management.html', students=students)

@app.route('/admin/add_user', methods=['POST'])
def create_user():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    name = request.form.get('name')
    reg_number = request.form.get('reg_number')
    if name and reg_number:
        new_student = Student(name=name, reg_number=reg_number)
        db.session.add(new_student)
        db.session.commit()
    return redirect(url_for('user_management'))

@app.route('/admin/edit_user/<int:student_id>', methods=['POST'])
def edit_user(student_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    student = Student.query.get_or_404(student_id)
    new_name = request.form.get('name')
    new_reg = request.form.get('reg_number')
    if new_name and new_reg:
        student.name = new_name
        student.reg_number = new_reg
        db.session.commit()
    return redirect(url_for('user_management'))

@app.route('/admin/delete_user/<int:student_id>', methods=['POST'])
def delete_user(student_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    return redirect(url_for('user_management'))

@app.route('/admin/reports', methods=['GET'])
def reports():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    today = date.today()
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day + timedelta(days=1)

    today_attendance = Attendance.query.filter(
        Attendance.timestamp >= start_of_day,
        Attendance.timestamp < end_of_day
    ).all()

    records = []
    for record in today_attendance:
        student = Student.query.filter_by(reg_number=record.reg_number).first()
        if student:
            records.append({
                'name': student.name,
                'reg_number': student.reg_number
            })

    return render_template('reports.html', today_attendance=records)

@app.route('/admin/download_reports', methods=['GET'])
def download_reports():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    today = date.today()
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day + timedelta(days=1)
    records = Attendance.query.filter(Attendance.timestamp >= start_of_day, Attendance.timestamp < end_of_day).all()

    csv_data = 'Name,Reg Number\n'
    for record in records:
        student = Student.query.filter_by(reg_number=record.reg_number).first()
        if student:
            csv_data += f'{student.name},{student.reg_number}\n'

    response = make_response(csv_data)
    response.headers["Content-Disposition"] = "attachment; filename=todays_attendance.csv"
    response.headers["Content-type"] = "text/csv"
    return response

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    app.run(debug=True)



