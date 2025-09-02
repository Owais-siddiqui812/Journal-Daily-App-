from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from datetime import datetime,date
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
import os

app=Flask(__name__) 


basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'journal.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY']='mysecretkey'

db=SQLAlchemy(app)

class User(db.Model):
    __tablename__='users'
    id= db.Column(db.Integer, primary_key=True)
    username=db.Column(db.String(100),unique=True,nullable=False)
    password=db.Column(db.Text,nullable=False)
    
class Entry(db.Model):
    __tablename__='entries'
    id=db.Column(db.Integer, primary_key=True)
    title=db.Column(db.String(200), nullable=False)
    content=db.Column(db.Text ,nullable=False)
    timestamp=db.Column(db.DateTime, default=datetime.utcnow)
    date=db.Column(db.Date, default=lambda: datetime.utcnow().date())
    user_id=db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    __table_args__ = (
        db.UniqueConstraint('user_id', 'date', name='unique_user_date'),
    )

with app.app_context():
    db.create_all()
@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}
    
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        username=request.form.get('username')
        password=request.form.get('password')
        if User.query.filter_by(username=username).first():
            return 'username already exists'
        hw_password=generate_password_hash(password)
        new_user=User(username=username,password=hw_password)
        db.session.add(new_user)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        

        user = User.query.filter_by(username=username).first()
        

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect('/')
        else:
            return 'Invalid username or password'
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id',None)
    return redirect('/login')


@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')
    user_id = session['user_id']
    entries = Entry.query.filter_by(user_id=user_id).order_by(Entry.timestamp.desc()).all()
    return render_template('dashboard.html', entries=entries)

@app.route('/save')
def save():
    if 'user_id' not in session:
        return redirect('/login')
    user_id = session['user_id']
    entries = Entry.query.filter_by(user_id=user_id).order_by(Entry.timestamp.desc()).all()
    return render_template('save.html', entries=entries)

@app.route('/add', methods=['POST'])
def add_entry():
    if 'user_id' not in session:
        return redirect('/login')
    if request.method=='POST':
        user_id=session['user_id']
        today=date.today()
        Existing=Entry.query.filter_by(user_id=user_id, date=today).first()
        if Existing:
            return 'You have already made an entry today!'
        title=request.form.get('title')
        content=request.form.get('content')
        new_entry=Entry(title=title, content=content, user_id=user_id)
        db.session.add(new_entry)
        try:
            db.session.commit()
            flash('✅ Entry added successfully!', 'success')
        except IntegrityError:
            db.session.rollback()
            flash('❌ You have already made an entry today!', 'danger')
        return redirect('/')
@app.route('/delete/<int:id>')
def delete_entry(id):
    if 'user_id'not in session:
        return redirect('/login')
    entry=Entry.query.get_or_404(id)
    if entry.user_id != session['user_id']:
        return 'Unauthorized', 403
    db.session.delete(entry)
    db.session.commit()
    flash('✅ Entry deleted successfully!', 'success')
    return redirect('/')

@app.route('/search', methods=['GET'])
def search():
    if 'user_id' not in session:
        return redirect('/login')
    results = []
    if request.method == 'GET':
        User_id = session['user_id']
        keyword= request.form.get('q')
        date_str= request.form.get('date')
        query= Entry.query.filter_by(user_id=User_id)
        if keyword:
            query = query.filter(
    or_(
        Entry.content.contains(keyword),
        Entry.title.contains(keyword)
    )
)
        if date_str:
            try:
                date_str=datetime.strptime(date_str, '%Y-%m-%d').date()
                query= query.filter(Entry.date==date_str)
            except ValueError:
                flash('❌ Invalid date format. Please use YYYY-MM-DD.', 'danger')
                return redirect('/search')
        results=query.all()
    return render_template('search.html', results=results)
        
if __name__ == '__main__':
    app.run(debug=True)