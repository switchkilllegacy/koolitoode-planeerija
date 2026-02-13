import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date

# Leiame 'kevadprojekt2026' kausta asukoha, olenemata sellest, kus fail asub
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.path.join(BASE_DIR, "tasks.db") # Ühendame tee ja failinime

def get_db_connection():
    """Loob ühenduse andmebaasiga ja tagastab selle."""
    conn = sqlite3.connect(DB_NAME)
    # Võimaldab veergudele ligi pääseda nimepidi (nt row['username'])
    conn.row_factory = sqlite3.Row 
    return conn

def init_db():
    """Loob andmebaasi tabelid vastavalt sinu skeemile."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Aktiveerime välisvõtmete toe SQLite-is
        cursor.execute("PRAGMA foreign_keys = ON;")

        # Kasutajate tabel
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # Õppeainete tabel
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """)

        # Ülesannete tabel
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            deadline TEXT,
            status TEXT DEFAULT 'pending',
            user_id INTEGER,
            subject_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id) REFERENCES subjects(id)
        )
        """)
        
        conn.commit()
    print(f"Andmebaas '{DB_NAME}' ja tabelid on initsialiseeritud.")



# --- KASUTAJATE HALDUS ---

print("67")
def add_user(username, password, first_name, last_name):
    """Lisab uue kasutaja andmebaasi, salvestades parooli turvaliselt."""

    # --- Kontroll ---
    if not username or not password or not first_name or not last_name:
        print("Viga: Kõik väljad peavad olema täidetud!")
        return False
    
    if len(password) < 6:
        print("Viga: Parool on liiga lühike!")
        return False

         # Teeme paroolist hash, et see oleks krüpteeritud
    hashed_password = generate_password_hash(password)

    clean_first = first_name.strip().title()
    clean_last = last_name.strip().title()
    formatted_fullname = f"{clean_last}, {clean_first}"

    with get_db_connection() as conn:
        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO users (username, password, fullname) VALUES (?, ?, ?)", 
                        (username, hashed_password, formatted_fullname))
            conn.commit()
            print(f"Kasutaja '{username}' ({formatted_fullname}) edukalt lisatud.")
            return True
        except sqlite3.IntegrityError:
            print(f"Viga: Kasutajanimi '{username}' on juba kasutusel.")
            return False

def get_user(username):
    """Otsib kasutajat kasutajanime järgi ja tagastab andmed (või None)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username,))
    user = cursor.fetchone()
    
    conn.close()
    
    if user:
        # Tagastame objekti, millest on lihtne andmeid lugeda
        return dict(user) 
    else:
        return None

def verify_user_login(username, password):
    """Kontrollib sisselogimisel, kas parool klapib."""
    user = get_user(username)
    if user and check_password_hash(user['password'], password):
        return True
    return False

def delete_user(username):
    """Kustutab kasutaja andmebaasist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM users WHERE LOWER(username) = LOWER(?)", (username,))
        
        if cursor.rowcount > 0:
            conn.commit()
            print(f"Kasutaja '{username}' on kustutatud.")
            return True
        else:
            print(f"Kasutajat '{username}' ei leitud.")
            return False
            
    conn.commit()

# --- ÜLESANNETE HALDUS (TASKS) ---

def add_task(user_id, subject_name, title, description, deadline):
    """
    Lisab uue ülesande konkreetsele kasutajale.
    NB! user_id peab olema number (kasutaja ID andmebaasist)
    """

    clean_subject = subject_name.strip().capitalize()
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. Leiame või loome aine ID
        # Otsime, kas aine on juba olemas
        cursor.execute("SELECT id FROM subjects WHERE name = ?", (clean_subject,))
        subject_row = cursor.fetchone()

        subject_id = None # Algväärtustamine, et vältida UnboundLocalError-i

        if subject_row:
            subject_id = subject_row['id']
        else:
            # Kui ainet polnud, lisame selle ja võtame uue ID
            try: 
                cursor.execute("INSERT INTO subjects (name) VALUES (?)", (clean_subject,))
                subject_id = cursor.lastrowid
                print(f"Loodi uus aine: {clean_subject} (ID: {subject_id})")
            except sqlite3.Error as e:
                print(f"Viga aine loomisel: {e}")
                return False
            
        if subject_id is None:
            print(f"Viga, ei suutnud tuvastada aine '{clean_subject} ID-d.")
            return False

        # 2. Lisame ülesande koos subject_id'ga
        try:
            cursor.execute("""
                INSERT INTO tasks (user_id, subject_id, title, description, deadline, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            """, (user_id, subject_id, title, description, deadline))
            conn.commit()
            print(f"Ülesanne '{title}' ({subject_name}) lisatud.")
            return True
        except sqlite3.Error as e:
            print(f"Viga: {e}")
            return False


def edit_task(task_id, new_title, new_description, new_deadline):
    """Võimaldab muuta olemasoleva ülesande andmeid."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks
            SET title = ?, description = ?, deadline = ?
            WHERE id = ?)
        """, (new_title, new_description, new_deadline, task_id))
        conn.commit()
        if cursor.rowcount > 0:
            print(f"Ülesanne ID {task_id} muudetud.")
            return True
        return False

def get_task_by_id(task_id):
    """Leiab ühe konkreetse ülesande ID järgi."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tasks.*, subjects.name as subject_name
            FROM tasks
            JOIN subjects ON tasks.subject_id = subjects.id
            WHERE tasks.id = ?
        """, (task_id,))
        return cursor.fetchone()

def update_task(task_id, subject_name, title, description, deadline):
    """Uuendab olemasolevat ülesannet."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM subjects WHERE name = ?", (subject_name,))
        subject = cursor.fetchone()

        if subject:
            subject_id = subject['id']
        else:
            cursor.execute("INSERT INTO subject (name) VALUES (?)", (subject_name,))
            subject_id = cursor.lastrowid

        cursor.execute("""
            UPDATE tasks
            SET subject_id = ?, title = ?, description = ?, deadline = ?
            WHERE id = ?
        """, (subject_id, title, description, deadline, task_id))

        conn.commit()
        return True

def mark_task_done(task_id):
    """Muudab ülesande staatuse 'done' peale."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'done' WHERE id = ?", (task_id,))
        conn.commit()
        if cursor.rowcount > 0:
            print(f"Ülesanne ID {task_id} märgitud tehtuks! ✅")
            return True
        else:
            print(f"Ülesannet ID {task_id} ei leitud.")
            return False
        
def mark_task_pending(task_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'pending' WHERE id = ?", (task_id,))
        conn.commit()
        return cursor.rowcount > 0
        
def delete_task(task_id):
    """Kustutab konkreetse ülesande ID järgi."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        if cursor.rowcount > 0:
            print(f"Ülesanne ID {task_id} kustutatud. 🗑️")
            return True
        else:
            print("Ülesannet ei leitud.")
            return False
        
def get_all_subjects():
    """Tagastab kõik ained, mis on andmebaasis olemas."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM subjects ORDER BY name ASC")
        subjects = cursor.fetchall()
        return [dict(s) for s in subjects]

def format_date_est(date_str):
    """Teeb '2026-04-13' -> '13. Aprill'"""
    if not date_str:
        return "Määramata"
    
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")

        kuud = ["", "Jaanuar", "Veebruar", "Märts", "Aprill", "Mai", "Juuni", 
                "Juuli", "August", "September", "Oktoober", "November", "Detsember"]
        
        return f"{dt.day}. {kuud[dt.month]}"
    except ValueError:
        return date_str

def get_user_tasks(user_id):
    """
    Tagastab ülesanded KOOS aine nime ja inimese nimega.
    Sorteeritud loomise aja järgi (uuemad allpool).
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Ühendame kolm tabelit: tasks + subjects + users
        query = """
            SELECT
                tasks.id,
                tasks.title,
                tasks.description,
                tasks.deadline,
                tasks.status,
                subjects.name as subject_name,
                users.fullname as student_name
            FROM tasks
            LEFT JOIN subjects ON tasks.subject_id = subjects.id
            LEFT JOIN users ON tasks.user_id = users.id
            WHERE tasks.user_id = ?
            ORDER BY tasks.deadline ASC
        """

        cursor.execute(query, (user_id,))
        tasks = cursor.fetchall()

        today_str = date.today().strftime("%Y-%m-%d")

        # Teeme andmebaasi read ilusaks Pythoni listiks
        results = []
        for task in tasks:
            task_dict = dict(task)
            task_dict['pretty_deadline'] = format_date_est(task_dict['deadline'])

            is_overdue = (task_dict['deadline'] < today_str and (task_dict['status'] != "done"))
            task_dict['is_overdue'] = is_overdue

            if task_dict['status'] == 'done':
                task_dict['emoji'] = "✅"
            elif task_dict['deadline'] < today_str:
                task_dict['emoji'] = "🔥"
            else:
                task_dict['emoji'] = "⏳"
            results.append(task_dict)
        
        return results

# --- TESTIMISE OSA ---
# See kood käivitub ainult siis, kui paned faili otse käima, 
# mitte siis, kui impordid seda Flaski rakendusse.

if __name__ == "__main__":
    # 1. Loome tabelid
    init_db()
    
    print("\n--- Testime kasutajate lisamist ---")
    add_user("mart", "salajane123", "mart", "tamm")
    add_user("kadri", "kooliprojekt2026", "KADRI", "KasK")
    add_user("mart", "uusparool", "mart", "võlts") # See peaks andma veateate (unikaalne nimi)

    print("\n--- Testime kasutaja info pärimist ---")
    user = get_user("mart")
    if user:
        print(f"Andmebaasist leitud nimi: {user['fullname']}")
        print(f"Kasutajanimi: {user['username']}")
    else:
        print("Viga: Kasutajat ei leitud.")
    
    print("\n--- Testime caps sensitive otsingut ---")
    
    otsingud = ["MART", "mart", "MaRt", "mArT"]
    
    for nimi in otsingud:
        leitud = get_user(nimi)
        if leitud:
            print(f"Otsisime '{nimi}' -> Leidsime: {leitud['username']}")
        else:
            print(f"Otsisime '{nimi}' -> Ei leidnud kedagi.")

    print("\n--- Testime sisselogimist (parooli kontroll) ---")
    if verify_user_login("mart", "salajane123"):
        print("Mart: Sisselogimine õnnestus!")
    else:
        print("Mart: Vale parool!")

    print("\n--- Testime kasutaja kustutamist ---")
    delete_user("mart")
    
    # Kontrollime, kas on kustutatud
    if get_user("mart") is None:
        print("Kontroll: Mart on andmebaasist kadunud.")

    print("\n--- Testime ülesannete lisamist ---")
    # 1. Kõigepealt peame saama kasutaja ID kätte
    user = get_user("kadri")
    if user:
        uid = user['id']
        print("\n--- Lisan ülesandeid ---")
        add_task(uid, "Matemaatika", "Kodutöö", "Õpik lk 45 ül 1-5", "2026-10-20")
        add_task(uid, "Ajalugu", "Essee", "Teine Maailmasõda (min 2 lk)", "2026-11-5")
        add_task(uid, "Matemaatika", "Kontrolltöö", "Kordamine geomeetria peale", "2026-10-22")

        print("\n--- Tulemus ---")
        tasks = get_user_tasks(uid)
        for t in tasks:
            print(f"{t['emoji']} [{t['subject_name']}] {t['title']} (ID: {t['id']})")
        
        print("\n--- TEST: Märgime esimese ülesande tehtuks ja kustutame viimase ---")

        first_task_id = tasks[0]['id']
        last_task_id = tasks[-1]['id']

        mark_task_done(first_task_id)
        delete_task(last_task_id)

        tasks = get_user_tasks(uid)

        print("\n--- Lõpptulemus ---")
        for t in tasks:
            print(f"{t['emoji']} [{t['subject_name']}] {t['title']}")
            print(f"   Tähtaeg: {t['pretty_deadline']}")
            print(f"   Sisu: {t['description']}")
            print("   ---")