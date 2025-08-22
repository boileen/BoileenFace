from models import db, Admin
from flask import Flask
from werkzeug.security import generate_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

with app.app_context():
    username = input("Enter admin username: ")
    password = input("Enter admin password: ")
    
    # Check if admin already exists
    if Admin.query.filter_by(username=username).first():
        print("⚠️ Admin already exists!")
    else:
        # ✅ Hash the password before storing it
        hashed_password = generate_password_hash(password)
        admin = Admin(username=username, password=hashed_password)
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin created successfully!")
