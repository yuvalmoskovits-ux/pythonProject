import socket
import threading
import sqlite3
import hashlib
from PIL import Image, ImageTk
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64
import re

KEY = b'1234567890123456'  # חייב להיות 16 בתים

# טענת כניסה:
# הפונקציה מקבלת מחרוזת טקסט רגילה (text) המיועדת להצפנה, ומניחה כי המפתח הסודי (KEY) מוגדר גלובלית וזמין לשימוש במערכת.
# טענת יציאה:
# הפונקציה מחזירה מחרוזת תווים מקודדת ב-Base64 המכילה את ה-nonce, ה-tag וה-ciphertext המצופנים. הפלט מבטיח שמידע שהוצפן באמצעים אלו מוגן מפני קריאה ללא המפתח המתאים ומפני שינוי זדוני (בזכות השימוש ב-tag), מבלי לשנות את מחרוזת המקור.
def encrypt_AES(text):
    cipher = AES.new(KEY, AES.MODE_EAX)
    nonce = cipher.nonce
    ciphertext, tag = cipher.encrypt_and_digest(text.encode())
    return base64.b64encode(nonce + tag + ciphertext).decode()

#טענת כניסה:
#הפונקציה מקבלת מחרוזת תווים (enc_text) המייצגת מידע מוצפן בפורמט Base64,
#ומניחה כי המפתח הסודי (KEY) המשמש לפענוח זהה בדיוק למפתח ששימש להצפנה המקורית וזמין במערכת.
#טענת יציאה:
#הפונקציה מפרקת את המחרוזת המוצפנת לרכיבי ה-nonce, ה-tag וה-ciphertext, ומבצעת פעולת פענוח ואימות.
#אם המידע תקין והמפתח נכון, הפונקציה מחזירה את הטקסט המקורי (Plaintext),
#אם המידע שונה או שהמפתח אינו מתאים, הפונקציה תזרוק שגיאת אימות (ValueError) ולא תחזיר את הטקסט.
def decrypt_AES(enc_text):
    data = base64.b64decode(enc_text.encode())
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]
    cipher = AES.new(KEY, AES.MODE_EAX, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext, tag).decode()

# טענת כניסה:
#הפונקציה מקבלת מחרוזת המייצגת את הסיסמה השמורה במערכת (stored_password) –
#בין אם היא כוללת salt מופרד בנקודתיים או סיסמה מוצפנת בפורמט ישן –
#ואת הסיסמה שהמשתמש הזין (entered_password).
#טענת יציאה:
#הפונקציה מבצעת חישוב hash על הסיסמה שהוזנה (תוך שימוש ב-salt שנשלף במידת הצורך) ומשווה אותו לסיסמה השמורה.
#הפונקציה מחזירה True אם הסיסמה שהוזנה תואמת לערך השמור, ו-False במקרה של אי-התאמה או במקרה של שגיאה בלתי צפויה במהלך העיבוד.
def verify_password(stored_password, entered_password):
    try:
        if ":" in stored_password:
            salt_hex, hashed = stored_password.split(":")
            salt = bytes.fromhex(salt_hex)
            check_hash = hashlib.sha256(salt + entered_password.encode()).hexdigest()
            return check_hash == hashed
        else:
            # סיסמה ישנה בלי salt
            check_hash = hashlib.sha256(entered_password.encode()).hexdigest()
            return check_hash == stored_password
    except:
        return False


#טענת כניסה:
#הפונקציה מקבלת מחרוזת טקסט (password) המייצגת את הסיסמה שהמשתמש מעוניין להגדיר,
#ומניחה שספריית re (Regular Expressions) מיובאת וזמינה לשימוש.
#טענת יציאה:
#הפונקציה בודקת את תקינות הסיסמה מול חמישה קריטריונים אבטחיים:
#אורך מינימלי, נוכחות אות גדולה, אות קטנה, ספרה ותו מיוחד.
#היא מחזירה זוג ערכים (Tuple): ערך בוליאני (True אם הסיסמה עומדת בכל התנאים, או False אם נכשלה)
#ומחרוזת טקסט המפרטת את השגיאה הראשונה שנמצאה (או מחרוזת ריקה במקרה של הצלחה).
def is_valid_password(password):
    if len(password) < 8:
        return False, "הסיסמה חייבת להיות לפחות 8 תווים"
    if not re.search(r"[A-Z]", password):
        return False, "חייבת להיות אות גדולה"
    if not re.search(r"[a-z]", password):
        return False, "חייבת להיות אות קטנה"
    if not re.search(r"\d", password):
        return False, "חייבת להיות ספרה"
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "חייב להיות תו מיוחד"

    return True, ""

DB_NAME = "school.db"
SERVER_IP = "0.0.0.0"
SERVER_PORT = 5555

#טענת כניסה:
# הפונקציה מקבלת מחרוזת טקסט המייצגת את הסיסמה של המשתמש.
#טענת יציאה:
# הפונקציה מחזירה מחרוזת המייצגת את ערך ה-hash של הסיסמה בפורמט Hexadecimal, המחושב באמצעות אלגוריתם SHA-256.
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# טענת כניסה:
# הפונקציה מניחה כי הקבוע `DB_NAME` מוגדר במערכת וכי ספריית `sqlite3` זמינה לשימוש.
#טענת יציאה:
# הפונקציה מוודאת קיומם של ארבעת הטבלאות הנדרשות במסד הנתונים
# (`users`, `teachers_profiles`, `students_profiles`, `lessons`)
# , שומרת את השינויים ומסגורת את הקשר למסד הנתונים בצורה תקינה.
def setup_database():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT PRIMARY KEY, password TEXT, role TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS teachers_profiles
                 (username TEXT PRIMARY KEY, city TEXT, address TEXT, price TEXT, phone TEXT, info TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS students_profiles
                 (username TEXT PRIMARY KEY, grade TEXT, units TEXT, phone TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS lessons
                 (teacher_user TEXT, day TEXT, hour TEXT, student_user TEXT)''')
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

#טענת כניסה:
# הפונקציה מקבלת אובייקט סוקט (`client_socket`) המייצג חיבור פעיל מול לקוח,
# ומניחה שקיימת הגדרה תקינה למסד הנתונים (`DB_NAME`) ופונקציות עזר זמינות להצפנה ואימות נתונים.
# טענת יציאה:
# הפונקציה מנהלת לולאת תקשורת מול הלקוח, מפענחת פקודות המגיעות מהסוקט
#ומבצעת את הפעולות המתאימות מול מסד הנתונים (רישום, התחברות, ניהול פרופילים או שיעורים),
# תוך שליחת תגובות מותאמות חזרה ללקוח וסגירת החיבור במקרה של שגיאה או סיום התקשורת.
def handle_client(client_socket):
    while True:
        try:
            msg = client_socket.recv(1024).decode()
            if not msg:
                break

            parts = msg.split("|")
            command = parts[0]

            if command == "REGISTER":
                user, enc_pwd, role = parts[1], parts[2], parts[3]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                pwd = decrypt_AES(enc_pwd)
                valid, message = is_valid_password(pwd)
                if not valid:
                    client_socket.send(f"REGISTER_FAIL|{message}".encode())
                    return
                try:
                    # פענוח AES
                    pwd = decrypt_AES(enc_pwd)

                    # ואז hash רגיל
                    encrypted_pwd = hash_password(pwd)
                    c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                              (user, encrypted_pwd, role))
                    conn.commit()
                    client_socket.send("REGISTER_SUCCESS".encode())
                except sqlite3.IntegrityError:
                    client_socket.send("REGISTER_FAIL".encode())
                finally:
                    conn.close()


            elif command == "LOGIN":
                user, enc_pwd = parts[1], parts[2]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                # פענוח AES
                pwd = decrypt_AES(enc_pwd)
                # בדיקה מול DB
                c.execute("SELECT password, role FROM users WHERE username=?", (user,))
                row = c.fetchone()
                if row and verify_password(row[0], pwd):
                    client_socket.send(f"LOGIN_SUCCESS|{row[1]}".encode())
                else:
                    client_socket.send("LOGIN_FAIL".encode())
                conn.close()

            elif command == "GET_MY_PROFILE":
                user = parts[1]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT city, address, price, phone, info FROM teachers_profiles WHERE username=?", (user,))
                row = c.fetchone()
                conn.close()
                if row:
                    data_str = "^".join(row)
                    client_socket.send(f"MY_PROFILE_DATA|{data_str}".encode())
                else:
                    client_socket.send("MY_PROFILE_EMPTY".encode())

            elif command == "UPDATE_PROFILE":
                user, city, addr, price, phone, info = parts[1], parts[2], parts[3], parts[4], parts[5], parts[6]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("INSERT OR REPLACE INTO teachers_profiles VALUES (?, ?, ?, ?, ?, ?)",
                          (user, city, addr, price, phone, info))
                conn.commit()
                conn.close()
                client_socket.send("PROFILE_UPDATED".encode())

            elif command == "UPDATE_STUDENT_PROFILE":
                user, grade, units, phone = parts[1], parts[2], parts[3], parts[4]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute(
                    "INSERT OR REPLACE INTO students_profiles (username, grade, units, phone) VALUES (?, ?, ?, ?)",
                    (user, grade, units, phone))
                conn.commit()
                conn.close()
                client_socket.send("STUDENT_PROFILE_UPDATED".encode())

            elif command == "GET_MY_STUDENT_PROFILE":
                user = parts[1]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT grade, units, phone FROM students_profiles WHERE username=?", (user,))
                row = c.fetchone()
                conn.close()
                if row:
                    data_str = "^".join(row)
                    client_socket.send(f"MY_STUDENT_DATA|{data_str}".encode())
                else:
                    client_socket.send("MY_STUDENT_EMPTY".encode())

            elif command == "GET_ALL_TEACHERS":
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT * FROM teachers_profiles")
                rows = c.fetchall()
                conn.close()
                teachers_str = ";".join([f"{r[0]}^{r[1]}^{r[2]}^{r[3]}^{r[4]}^{r[5]}" for r in rows])
                client_socket.send(f"ALL_TEACHERS|{teachers_str}".encode())

            elif command == "ADD_SCHEDULE":
                teacher = parts[1]
                schedule_str = parts[2]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                try:
                    c.execute("DELETE FROM lessons WHERE teacher_user=? AND student_user='None'", (teacher,))
                    items = schedule_str.split(";")
                    for item in items:
                        if item:
                            day, hour = item.split(",")
                            c.execute("SELECT * FROM lessons WHERE teacher_user=? AND day=? AND hour=?",
                                      (teacher, day, hour))
                            if not c.fetchone():
                                c.execute(
                                    "INSERT INTO lessons (teacher_user, day, hour, student_user) VALUES (?, ?, ?, ?)",
                                    (teacher, day, hour, "None"))
                    conn.commit()
                    client_socket.send("SCHEDULE_ADDED".encode())
                except Exception as e:
                    client_socket.send(f"ERROR: {e}".encode())
                finally:
                    conn.close()

            elif command == "GET_TEACHER_LESSONS":
                teacher_user = parts[1]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT day, hour, student_user FROM lessons WHERE teacher_user=?", (teacher_user,))
                rows = c.fetchall()
                conn.close()
                lessons_str = ";".join([f"{r[0]},{r[1]},{r[2]}" for r in rows])
                client_socket.send(f"MY_LESSONS|{lessons_str}".encode())

            elif command == "GET_STUDENT_LESSONS":
                student_user = parts[1]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT teacher_user, day, hour FROM lessons WHERE student_user=?", (student_user,))
                rows = c.fetchall()
                conn.close()
                lessons_str = ";".join([f"{r[0]},{r[1]},{r[2]}" for r in rows])
                client_socket.send(f"STUDENT_LESSONS_DATA|{lessons_str}".encode())

            elif command == "BOOK_LESSON_COORD":
                teacher, day, hour, student = parts[1], parts[2], parts[3], parts[4]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT * FROM lessons WHERE teacher_user=? AND day=? AND hour=? AND student_user='None'",
                          (teacher, day, hour))
                row = c.fetchone()
                if row:
                    c.execute("UPDATE lessons SET student_user=? WHERE teacher_user=? AND day=? AND hour=?",
                              (student, teacher, day, hour))
                    conn.commit()
                    client_socket.send("BOOK_SUCCESS".encode())
                else:
                    client_socket.send("BOOK_FAIL".encode())
                conn.close()

            elif command == "CANCEL_LESSON":
                teacher, day, hour, student = parts[1], parts[2], parts[3], parts[4]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute(
                    "UPDATE lessons SET student_user='None' WHERE teacher_user=? AND day=? AND hour=? AND student_user=?",
                    (teacher, day, hour, student))
                if c.rowcount > 0:
                    conn.commit()
                    client_socket.send("CANCEL_SUCCESS".encode())
                else:
                    client_socket.send("CANCEL_FAIL".encode())
                conn.close()

            elif command == "GET_STUDENT_DETAILS":
                target_student = parts[1]
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("SELECT grade, units, phone FROM students_profiles WHERE username=?", (target_student,))
                row = c.fetchone()
                conn.close()

                if row:
                    response = f"STUDENT_DETAILS|{row[0]}|{row[1]}|{row[2]}"
                    client_socket.send(response.encode())
                else:
                    client_socket.send("STUDENT_NOT_FOUND".encode())

        except Exception as e:
            print(f"Error: {e}")
            break

    client_socket.close()

#טענת כניסה:
#הפונקציה מניחה שקיימים קבועים מוגדרים (`SERVER_IP`, `SERVER_PORT`) ושפונקציית העזר `setup_database`
# ופונקציית הטיפול בלקוח `handle_client` זמינות במרחב השמות.
#טענת יציאה:
# הפונקציה מאתחלת את מסד הנתונים, מקימה שרת TCP המאזין לבקשות נכנסות,
# ומנהלת לולאה אינסופית שבה כל לקוח שמתחבר מוקצה ל-Thread נפרד המריץ את `handle_client`,
# ובכך מאפשרת עבודה במקביל מול מספר לקוחות.
def start_server():
    setup_database()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((SERVER_IP, SERVER_PORT))
    server.listen(5)
    print(f"Server is running on port {SERVER_PORT}...")
    while True:
        client_socket, addr = server.accept()
        threading.Thread(target=handle_client, args=(client_socket,)).start()


if __name__ == "__main__":
    start_server()