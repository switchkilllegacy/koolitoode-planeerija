import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash
# Impordime funktsioonid oma backend kaustast
import backend.database_manager as db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "mingi-suvaline-varuvõti")

# Käivitame andmebaasi
db.init_db()

@app.route('/')
def index():
    if 'username' in session:
        user = db.get_user(session['username'])
        if not user:
            session.clear()
            return redirect(url_for('login'))
        
        tasks = db.get_user_tasks(user['id'])
        subjects = db.get_all_subjects()

        return render_template('index.html', tasks=tasks, subjects=subjects, user=user)
    
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        if db.verify_user_login(username, password):
            session['username'] = username
            return redirect(url_for('index'))
        else:
            flash("Vale kasutajanimi või parool!", "error")

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        fullname = request.form['fullname']

        nimed = fullname.strip().split(" ", 1)
        if len(nimed) < 2:
            flash("Palun sisesta ees- ja perekonnanimi!", "error")
        else:
            first_name = nimed[0]
            last_name = nimed[1]

            if db.add_user(username, password, first_name, last_name):
                flash("Konto loodud! Logi sisse.", "success")
                return redirect(url_for('login'))
            else:
                flash("See kasutajanimi on juba võetud.", "error")

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/add_task', methods=['POST'])
def add_task_route():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    user = db.get_user(session['username'])

    subject = request.form.get('subject')
    title = request.form.get('title')
    desc = request.form.get('description')
    date = request.form.get('deadline')

    db.add_task(user['id'], subject, title, desc, date)

    return redirect(url_for('index'))

@app.route('/update_task/<int:task_id>/<action>')
def update_task_route(task_id, action):
    if 'username' not in session:
        return redirect(url_for('login'))
    
    if action == 'done':
        db.mark_task_done(task_id)
    elif action == 'undo':
        db.mark_task_pending(task_id)
    elif action == 'delete':
        db.delete_task(task_id)

    return redirect(url_for('index'))

@app.route('/edit_task/<int:task_id>', methods=['GET', 'POST'])
def edit_task(task_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    
    if request.method == "POST":
        subject = request.form.get('subject')
        title = request.form.get('title')
        desc = request.form.get('description')
        date = request.form.get('deadline')

        db.update_task(task_id, subject, title, desc, date)
        flash("Ülesanne edukalt muudetud!", "success")
        return redirect(url_for('index'))
    
    task = db.get_task_by_id(task_id)
    subjects = db.get_all_subjects()

    if not task:
        flash("Seda ülesannet ei leitud.", "error")
        return redirect(url_for('index'))
    
    return render_template('edit_task.html', task=task, subjects=subjects)

if __name__ == '__main__':
    debug_mode = os.getenv("DEBUG") == "True"
    app.run(debug=debug_mode)