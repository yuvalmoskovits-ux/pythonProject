import socket
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64
import re
import string

key = b'1234567890123456'  # חייב להיות 16/24/32 בתים

#טענת כניסה:
# הפונקציה מקבלת מחרוזת טקסט המייצגת את סיסמת המשתמש כפי שהוזנה בלקוח,
# ומניחה שהמשתנה `key` מוגדר מראש ומתאים לדרישות אלגוריתם ה-AES.
#טענת יציאה:
# הפונקציה מחזירה מחרוזת טקסט מקודדת ב-Base64 המכילה את ה-`nonce`, ה-`tag`
# והטקסט המוצפן, לאחר שהצפינה את הסיסמה באמצעות AES במצב EAX.
def encrypt_password(password):
    cipher = AES.new(key, AES.MODE_EAX)
    nonce = cipher.nonce
    ciphertext, tag = cipher.encrypt_and_digest(password.encode())
    return base64.b64encode(nonce + tag + ciphertext).decode()

#טענת כניסה:
# הפונקציה מקבלת מחרוזת טקסט המייצגת את הסיסמה המוצפנת בפורמט Base64,
# ומניחה שהמפתח `key` המוגדר בלקוח זהה למפתח ששימש להצפנה המקורית וזמין לשימוש.
#טענת יציאה:
# הפונקציה מחלצת את ה-`nonce`, ה-`tag` והטקסט המוצפן מהמחרוזת,
# מאמתת את תקינות הנתונים ומבצעת פענוח (Decryption) כדי להחזיר את הסיסמה המקורית בפורמט טקסט רגיל.
def decrypt_password(enc_password):
    data = base64.b64decode(enc_password.encode())
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext, tag).decode()

# טענת כניסה:
# הפונקציה מקבלת מחרוזת טקסט המייצגת את סיסמת המשתמש, ומניחה שספריית `re` מיובאת וזמינה לשימוש.
# טענת יציאה:
# הפונקציה מחזירה זוג ערכים המציין האם הסיסמה עומדת בדרישות האבטחה
# (אורך מינימלי, אותיות גדולות וקטנות, ספרות ותווים מיוחדים),
# יחד עם הודעת שגיאה מפורטת במידה והסיסמה אינה תקינה.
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


SERVER_IP = "127.0.0.1"
SERVER_PORT = 5555

# --- ערכת צבעים ---
BG_COLOR = "#E3F2FD"
ph_COLOR = "#1565C0"
BTN_COLOR = "#1976D2"
BTN_TXT_COLOR = "white"
CARD_BG = "white"
AVAILABLE_COLOR = "#66BB6A"
UNAVAILABLE_COLOR = "#ECEFF1"


class SchoolClient:

    # טענת כניסה:
    # הפונקציה מקבלת אובייקט `root` המהווה את חלון ה-Tkinter הראשי,
    # ומניחה שהקבועים `BG_COLOR`, `SERVER_IP` ו-`SERVER_PORT` מוגדרים במערכת,
    # וכי השרת פעיל וזמין לחיבור בכתובת המצוינת.
    # טענת יציאה:
    # הפונקציה מאתחלת את ממשק המשתמש (כותרת, גודל וצבע רקע), מבצעת חיבור מול השרת באמצעות Socket,
    # יוצרת את ה-Frame הראשי של האפליקציה ומזמנת את מסך ההתחברות הראשוני.
    # במידה והחיבור לשרת נכשל, הפונקציה מציגה הודעת שגיאה וסוגרת את האפליקציה.
    def __init__(self, root):
        self.root = root
        self.root.title("Easy Sched - מערכת לניהול שיעורים")
        self.root.geometry("600x750")
        self.root.configure(bg=BG_COLOR)

        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((SERVER_IP, SERVER_PORT))
        except Exception as e:
            messagebox.showerror("שגיאה", f"לא ניתן להתחבר לשרת: {e}")
            root.destroy()
            return

        self.current_user = None
        self.current_role = None

        self.main_frame = tk.Frame(root, bg=BG_COLOR)
        self.main_frame.pack(fill="both", expand=True)

        self.build_login_screen()

    # טענת כניסה:
    # הפונקציה מקבלת אובייקט מסוג Frame (`self.main_frame`) ומניחה כי הוא אובייקט תקין של ממשק המשתמש (Tkinter).
    # טענת יציאה:
    # הפונקציה עוברת על כל הווידג'טים (כפתורים, תוויות, שדות קלט וכדומה)
    # שמוכלים בתוך ה-Frame הראשי ומשמידה אותם, ובכך מנקה את התוכן הנוכחי מהמסך לקראת טעינת מסך חדש.
    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    # טענת כניסה:
    # הפונקציה מניחה כי החלון הראשי וה-Frame הראשי כבר אותחלו,
    # וכי קיימות פונקציות עזר (`clear_frame`, `send_login`, `build_register_screen`) בתוך המחלקה.
    # טענת יציאה:
    # הפונקציה מנקה את תוכן המסך הנוכחי ומציבה מחדש רכיבים גרפיים ליצירת מסך התחברות הכולל תצוגת לוגו (או טקסט חלופי),
    # כרטיס אינטראקטיבי עם שדות הזנה למשתמש ולסיסמה, וכפתורי פעולה המאפשרים התחברות או מעבר להרשמה.
    def build_login_screen(self):
        self.clear_frame()

        self.main_frame.config(bg="#F4F7F6")

        # --- צד שמאל/מרכז: הלוגו ---
        try:
            image_path = r"C:\Users\User\OneDrive\מסמכים\Cyber\your_logo.png"
            img = Image.open(image_path)
            img = img.resize((500, 300))
            self.bg_photo_side = ImageTk.PhotoImage(img)
            logo_label = tk.Label(self.main_frame, image=self.bg_photo_side, bg="#F4F7F6")
            logo_label.place(relx=0.3, rely=0.5, anchor="center")
        except Exception as e:
            # אם אין תמונה, כותרת גדולה בצד
            tk.Label(self.main_frame, text="EasySched", font=("Segoe UI", 48, "bold"),
                     bg="#F4F7F6", fg="#2C3E50").place(relx=0.3, rely=0.5, anchor="center")

        # --- צד ימין: כרטיס ההתחברות ---
        card = tk.Frame(self.main_frame, bg="white", padx=50, pady=40,
                        highlightbackground="#E5E7E9", highlightthickness=1)
        card.place(relx=0.7, rely=0.5, anchor="center")

        tk.Label(card, text="ברוכים הבאים", font=("Arial", 18, "bold"),
                 bg="white", fg="#2C3E50").pack(pady=(0, 5))

        tk.Label(card, text="התחברות למערכת", font=("Arial", 11),
                 bg="white", fg="#7F8C8D").pack(pady=(0, 25))

        tk.Label(card, text="?מהו שמך", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.entry_user = tk.Entry(card, font=("Arial", 13), width=28, bg="#F8F9F9", relief="solid", bd=1)
        self.entry_user.pack(pady=(3, 15), ipady=6)

        tk.Label(card, text="הכנס/י את סיסמתך", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.entry_pwd = tk.Entry(card, show="*", font=("Arial", 13), width=28, bg="#F8F9F9", relief="solid", bd=1)
        self.entry_pwd.pack(pady=(3, 25), ipady=6)

        login_btn = tk.Button(card, text="היכנס לחשבון", command=self.send_login,
                              bg="#3498DB", fg="white", font=("Arial", 13, "bold"),
                              width=25, relief="flat", cursor="hand2")
        login_btn.pack(pady=5, ipady=6)

        tk.Button(card, text="עוד אין לך חשבון? להרשמה", command=self.build_register_screen,
                  bg="white", fg="#2980B9", borderwidth=0, font=("Arial", 11, "underline"),
                  cursor="hand2").pack(pady=(15, 0))

    # טענת כניסה:
    # הפונקציה מניחה כי החלון הראשי וה-Frame הראשי אותחלו, וכי קיימות פונקציות עזר
    # (`clear_frame`, `send_register`, `build_login_screen`, `update_pwd_requirements`) המוגדרות במחלקה.
    # טענת יציאה:
    # הפונקציה מנקה את המסך ומציבה ממשק הרשמה הכולל תצוגת לוגו,
    # טופס הזנת פרטים (שם משתמש, סיסמה), אינדיקטורים חזותיים בזמן אמת לדרישות הסיסמה,
    # בחירת תפקיד (תלמיד/מורה) וכפתורי פעולה לשליחת הנתונים או חזרה למסך ההתחברות.
    def build_register_screen(self):
        self.clear_frame()
        self.main_frame.config(bg="#F4F7F6")

        try:
            image_path = r"C:\Users\User\OneDrive\מסמכים\Cyber\your_logo2.jpeg"
            img = Image.open(image_path)
            img = img.resize((500, 400))
            self.bg_photo_side = ImageTk.PhotoImage(img)
            logo_label = tk.Label(self.main_frame, image=self.bg_photo_side, bg="#F4F7F6")
            logo_label.place(relx=0.3, rely=0.5, anchor="center")
        except Exception as e:
            # אם אין תמונה, כותרת גדולה בצד
            tk.Label(self.main_frame, text="EasySched", font=("Segoe UI", 48, "bold"),
                     bg="#F4F7F6", fg="#2C3E50").place(relx=0.3, rely=0.5, anchor="center")

        card = tk.Frame(self.main_frame, bg="white", padx=50, pady=30, highlightbackground="#E5E7E9",
                        highlightthickness=1)
        card.place(relx=0.7, rely=0.5, anchor="center")

        tk.Label(card, text="יצירת חשבון חדש", font=("Segoe UI", 22, "bold"), bg="white", fg="#2C3E50").pack(
            pady=(0, 20))

        tk.Label(card, text="?מהו שמך", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.reg_user = tk.Entry(card, font=("Arial", 13), width=28, bg="#F8F9F9", relief="solid", bd=1)
        self.reg_user.pack(pady=(3, 10), ipady=5)

        tk.Label(card, text=":צור סיסמה", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.pwd_var = tk.StringVar()
        self.pwd_var.trace_add("write", self.update_pwd_requirements)
        self.reg_pwd = tk.Entry(card, textvariable=self.pwd_var, show="*", font=("Arial", 13), width=28, bg="#F8F9F9",
                                relief="solid", bd=1)
        self.reg_pwd.pack(pady=(3, 5), ipady=5)

        tk.Label(card, text=":הסיסמה צריכה לכלול", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.req_len = tk.Label(card, text="לפחות 8 תווים •", font=("Arial", 9), bg="white", fg="#E74C3C")
        self.req_len.pack(anchor="e")

        self.req_upper = tk.Label(card, text="(A-Z) אות גדולה •", font=("Arial", 9), bg="white", fg="#E74C3C")
        self.req_upper.pack(anchor="e")

        self.req_lower = tk.Label(card, text="(a-z) אות קטנה •", font=("Arial", 9), bg="white", fg="#E74C3C")
        self.req_lower.pack(anchor="e")

        self.req_num = tk.Label(card, text="(0-9) מספר •", font=("Arial", 9), bg="white", fg="#E74C3C")
        self.req_num.pack(anchor="e")

        self.req_special = tk.Label(card, text="(!@#$) תו מיוחד •", font=("Arial", 9), bg="white",
                                    fg="#E74C3C")
        self.req_special.pack(anchor="e")

        self.req_space = tk.Label(card, text="ללא רווחים •", font=("Arial", 9), bg="white", fg="#2ECC71")
        self.req_space.pack(anchor="e", pady=(0, 10))

        tk.Label(card, text=":אני נרשם בתור", bg="white", font=("Arial", 11, "bold"), fg="#34495E").pack(anchor="e")
        self.role_var = tk.StringVar(value="Student")
        radio_frame = tk.Frame(card, bg="white")
        radio_frame.pack(pady=(5, 20))
        tk.Radiobutton(radio_frame, text="תלמיד", variable=self.role_var, value="Student", bg="white",
                       font=("Arial", 11)).pack(side="right", padx=15)
        tk.Radiobutton(radio_frame, text="מורה", variable=self.role_var, value="Teacher", bg="white",
                       font=("Arial", 11)).pack(side="left", padx=15)

        tk.Button(card, text="בצע הרשמה", command=self.send_register, bg="#1B5E20", fg="white",
                  font=("Arial", 13, "bold"), width=25, relief="flat", cursor="hand2").pack(pady=5, ipady=6)
        tk.Button(card, text="חזור להתחברות", command=self.build_login_screen, bg="white", fg="#7F8C8D", borderwidth=0,
                  font=("Arial", 11, "underline"), cursor="hand2").pack(pady=(10, 0))

    # טענת כניסה:
    # הפונקציה נקראת בכל שינוי בערך שדה הסיסמה (`pwd_var`) ומניחה כי קיימים אובייקטי תווית (`Label`)
    # תקינים המוגדרים בתוך המחלקה עבור כל דרישת אבטחה, וכי הספרייה `string` מיובאת.
    # טענת יציאה:
    # הפונקציה מבצעת בדיקה בזמן אמת של הסיסמה שהוזנה מול ששת הקריטריונים
    # (אורך, אות גדולה, אות קטנה, ספרה, תו מיוחד והיעדר רווחים)
    # ומעדכנת את הצבע החזותי של תוויות הטקסט במסך (ירוק להצלחה, אדום לכישלון) כדי לספק משוב מיידי למשתמש.
    def update_pwd_requirements(self, *args):
        pwd = self.pwd_var.get()

        SUCCESS = "#2ECC71"  # ירוק
        FAIL = "#E74C3C"  # אדום

        # 1. אורך
        self.req_len.config(fg=SUCCESS if len(pwd) >= 8 else FAIL)

        # 2. אות גדולה
        self.req_upper.config(fg=SUCCESS if any(c.isupper() for c in pwd) else FAIL)

        # 3. אות קטנה
        self.req_lower.config(fg=SUCCESS if any(c.islower() for c in pwd) else FAIL)

        # 4. מספר
        self.req_num.config(fg=SUCCESS if any(c.isdigit() for c in pwd) else FAIL)

        # 5. תו מיוחד
        has_special = any(c in string.punctuation for c in pwd)
        self.req_special.config(fg=SUCCESS if has_special else FAIL)

        # 6. רווחים
        self.req_space.config(fg=FAIL if (" " in pwd or len(pwd) == 0) else SUCCESS)

    # טענת כניסה:
    # הפונקציה מקבלת את פרטי ההרשמה שהמשתמש הזין בשדות הקלט (שם משתמש, סיסמה ותפקיד),
    # ומניחה כי הפונקציות `is_valid_password` ו-`encrypt_password` זמינות, וכי קיים חיבור סוקט תקין לשרת.
    # טענת יציאה:
    # הפונקציה מוודאת את תקינות הקלט, מצפינה את הסיסמה, שולחת בקשת הרשמה לשרת ומטפלת בתגובת השרת:
    # במידה וההרשמה הצליחה, היא מעבירה את המשתמש למסך ההתחברות;
    # במידה ונכשלה או אירעה שגיאת תקשורת, היא מציגה הודעת שגיאה מתאימה למשתמש.
    def send_register(self):
        user = self.reg_user.get()
        pwd = self.reg_pwd.get()

        valid, message = is_valid_password(pwd)
        if not valid:
            messagebox.showerror("סיסמה לא תקינה", message)
            return

        role = self.role_var.get()

        if not user or not pwd:
            messagebox.showwarning("חסרים פרטים", "נא למלא שם משתמש וסיסמה")
            return

        encrypted_pwd = encrypt_password(pwd)

        try:
            self.client_socket.send(f"REGISTER|{user}|{encrypted_pwd}|{role}".encode())
            resp = self.client_socket.recv(1024).decode()
            if resp == "REGISTER_SUCCESS":
                messagebox.showinfo("הצלחה", "נרשמת בהצלחה!❤ כעת התחבר.")
                self.build_login_screen()
            else:
                messagebox.showerror("שגיאה", "שם המשתמש תפוס, נסה אחר.")
        except:
            messagebox.showerror("שגיאה", "תקלה בתקשורת עם השרת")

    # טענת כניסה:
    # הפונקציה מקבלת את שם המשתמש והסיסמה שהוזנו בשדות הקלט,
    # ומניחה כי הפונקציה `encrypt_password` זמינה, ושקיים חיבור סוקט פעיל מול השרת.
    # טענת יציאה:
    # הפונקציה מצפינה את הסיסמה, שולחת בקשת התחברות לשרת ומעבדת את התגובה:
    # אם ההתחברות הצליחה, היא שומרת את פרטי המשתמש ומעבירה אותו למסך הניהול המתאים (מורה או תלמיד)
    # בהתאם לתפקיד שהוחזר; במקרה של כישלון או שגיאת תקשורת, היא מציגה הודעת שגיאה מתאימה למשתמש.
    def send_login(self):
        user = self.entry_user.get()
        pwd = self.entry_pwd.get()

        if not user or not pwd:
            return

        encrypted_pwd = encrypt_password(pwd)

        try:
            self.client_socket.send(f"LOGIN|{user}|{encrypted_pwd}".encode())
            resp = self.client_socket.recv(1024).decode()

            if resp.startswith("LOGIN_SUCCESS"):
                role = resp.split("|")[1]
                self.current_user = user
                self.current_role = role

                if role == "Teacher":
                    self.build_teacher_dashboard()
                else:
                    self.build_student_dashboard()
            else:
                messagebox.showerror("שגיאה", "שם משתמש או סיסמה שגויים")
        except:
            messagebox.showerror("שגיאה", "תקלה בהתחברות")


    # ------------------ TEACHER AREA ------------------

    # טענת כניסה:
    # הפונקציה מניחה שמשתמש מורה התחבר בהצלחה למערכת,
    # שהחיבור לסוקט פעיל, ושהפונקציות `clear_frame`, `show_teacher_profile`
    # , `show_schedule_builder` ו-`show_teacher_home` קיימות במחלקה.
    # טענת יציאה:
    # הפונקציה מאתחלת את ה-Dashboard של המורה, בודקת מול השרת את מצב השלמת הפרופיל וקיום יומן שיעורים,
    # ומנתבת את המשתמש למסך המתאים (השלמת פרופיל, בניית יומן או מסך הבית) בהתאם למידע שהתקבל מהשרת.
    def build_teacher_dashboard(self):
        self.clear_frame()

        header = tk.Frame(self.main_frame, bg=ph_COLOR, pady=10)
        header.pack(fill="x")
        tk.Label(header, text=f"Easy Sched - שלום {self.current_user}", font=("Arial", 16, "bold"), bg=ph_COLOR,
                 fg="white").pack()

        self.content_frame = tk.Frame(self.main_frame, bg=BG_COLOR)
        self.content_frame.pack(fill="both", expand=True, padx=10)

        try:
            # --- שלב 1: בדיקת פרופיל ---
            self.client_socket.send(f"GET_MY_PROFILE|{self.current_user}".encode())
            profile_resp = self.client_socket.recv(4096).decode()

            is_profile_complete = False
            if profile_resp.startswith("MY_PROFILE_DATA"):
                parts = profile_resp.split("|")
                if len(parts) > 1 and parts[1].strip():
                    vals = parts[1].split("^")
                    if len(vals) == 5 and all(val.strip() != "" for val in vals):
                        is_profile_complete = True

            if not is_profile_complete:
                messagebox.showinfo("השלמת פרופיל", "ברוך הבא! ראשית, עליך למלא את פרטי הפרופיל שלך.")
                self.show_teacher_profile()
                return

            self.client_socket.send(f"GET_TEACHER_LESSONS|{self.current_user}".encode())
            lessons_resp = self.client_socket.recv(4096).decode()

            has_schedule = False
            if lessons_resp.startswith("MY_LESSONS"):
                data = lessons_resp.split("|")[1]
                if data.strip():
                    has_schedule = True

            if not has_schedule:
                messagebox.showinfo("הגדרת יומן",
                                    "הפרופיל שלך מוכן! כעת, הגדר את שעות הפעילות שלך כדי שתלמידים יוכלו לקבוע שיעור.")
                self.show_schedule_builder()
                return

            self.show_teacher_home()

        except Exception as e:
            print(f"Error in dashboard redirection: {e}")
            self.show_teacher_home()

    # טענת כניסה:
    # הפונקציה מניחה שמשתמש המורה מחובר, ש-`content_frame` מאותחל, ושפונקציות העזר
    # (`show_teacher_profile`, `show_current_schedule`, `show_teacher_lessons`, `build_login_screen`) מוגדרות במחלקה.
    # טענת יציאה:
    # הפונקציה מנקה את התוכן הקיים ב-`content_frame` ובונה את תפריט הניווט הראשי של המורה,
    # הכולל כותרת ושלושה כפתורי פעולה מרכזיים (פרופיל, יומן, שיעורים)
    # וכן כפתור התנתקות, המאפשרים למשתמש לעבור בין המסכים השונים במערכת.
    def show_teacher_home(self):
        for w in self.content_frame.winfo_children(): w.destroy()

        tk.Label(self.content_frame, text="אזור אישי - מורה", font=("Arial", 24, "bold"), bg=BG_COLOR,
                 fg="#00796B").pack(pady=40)

        buttons_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
        buttons_frame.pack(pady=10)

        btn_style = {"font": ("Arial", 16, "bold"), "width": 22, "fg": "white"}

        tk.Button(buttons_frame, text="👤 הפרופיל שלי", bg="#00695C",
                  command=self.show_teacher_profile, **btn_style).pack(pady=15, ipady=8)

        tk.Button(buttons_frame, text="📅 ניהול יומן ושעות", bg="#00897B",
                  command=self.show_current_schedule, **btn_style).pack(pady=15, ipady=8)

        tk.Button(buttons_frame, text="👨‍🎓 התלמידים והשיעורים שלי", bg="#26A69A",
                  command=self.show_teacher_lessons, **btn_style).pack(pady=15, ipady=8)

        tk.Button(self.content_frame, text="התנתק", font=("Arial", 14, "bold"), fg="white", bg="#37474F", width=15,
                  command=self.build_login_screen).pack(pady=50, ipady=5)

    # טענת כניסה:
    # הפונקציה מניחה שמשתמש המורה מחובר למערכת, ש-`content_frame` מאותחל,
    # ושקיימות הפונקציות `show_teacher_home` ו-`save_profile` במחלקה.
    # טענת יציאה:
    # הפונקציה בונה את מסך עריכת הפרופיל למורה, הכולל שדות קלט לפרטים אישיים,
    # טוענת נתונים קיימים מהשרת (במידה וקיימים) ומציגה כפתור לשמירת השינויים שביצע המשתמש.
    def show_teacher_profile(self):
        for w in self.content_frame.winfo_children():
            w.destroy()

        self.content_frame.grid_columnconfigure(0, weight=1)

        tk.Button(self.content_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", command=self.show_teacher_home).grid(row=0, column=0, sticky="ne", padx=20,
                                                                                 pady=10)

        tk.Label(self.content_frame, text="📝 עריכת פרופיל מורה", font=("Arial", 24, "bold"),
                 bg=BG_COLOR, fg="#0277BD").grid(row=1, column=0, pady=(5, 15))

        self.card = tk.Frame(self.content_frame, bg="white", relief="flat",
                             highlightbackground="#E0E0E0", highlightthickness=1, padx=30, pady=20)
        self.card.grid(row=2, column=0, pady=10, padx=40)

        self.entries = {}
        fields = [("📍 עיר מגורים", "city"), ("🏠 כתובת", "addr"), ("💰 מחיר לשיעור", "price"),
                  ("📞 טלפון ליצירת קשר", "phone"), ("✨ פרטים עליי", "info")]

        for label_text, key in fields:
            tk.Label(self.card, text=":" + label_text, bg="white", font=("Arial", 12, "bold"), fg="#455A64").pack(
                anchor="e", pady=(10, 2))

            if key == "info":
                self.entries[key] = tk.Text(self.card, font=("Arial", 12), width=50, height=6, highlightthickness=1,
                                            highlightbackground="#CFD8DC", relief="flat", wrap="word")
                self.entries[key].tag_configure("rtl", justify="right")
                self.entries[key].pack(pady=(0, 5))
            else:
                self.entries[key] = tk.Entry(self.card, font=("Arial", 12), width=40, highlightthickness=1,
                                             highlightbackground="#CFD8DC", relief="flat", justify="right")
                self.entries[key].pack(pady=(0, 5), ipady=8)

        try:
            self.client_socket.send(f"GET_MY_PROFILE|{self.current_user}".encode())
            resp = self.client_socket.recv(4096).decode()
            if resp.startswith("MY_PROFILE_DATA"):
                vals = resp.split("|")[1].split("^")
                if len(vals) >= 5:
                    self.entries["city"].insert(0, vals[0])
                    self.entries["addr"].insert(0, vals[1])
                    self.entries["price"].insert(0, vals[2])
                    self.entries["phone"].insert(0, vals[3])
                    self.entries["info"].insert("1.0", vals[4])
        except Exception as ex:
            print(f"Error loading profile: {ex}")

        save_btn = tk.Button(self.content_frame, text="✅ שמור פרופיל והמשך",
                             command=self.save_profile, bg="#27AE60", fg="white",
                             font=("Arial", 14, "bold"), padx=25, pady=12, relief="flat")
        save_btn.grid(row=3, column=0, pady=20)

        save_btn.bind("<Enter>", lambda e: save_btn.config(bg="#219150"))
        save_btn.bind("<Leave>", lambda e: save_btn.config(bg="#27AE60"))

    # טענת כניסה:
    # הפונקציה מניחה שכל שדות הקלט ב-`self.entries` מאותחלים,
    # שקיים חיבור סוקט פעיל מול השרת, ושהמשתמש `self.current_user` מזוהה במערכת.
    # טענת יציאה:
    # הפונקציה אוספת את הנתונים מכל שדות הקלט (כולל שדות טקסט), מוודאת שכל השדות מלאים,
    # שולחת בקשת עדכון לשרת ומטפלת בתגובת השרת (הודעת הצלחה או שגיאה בהתאם לתגובה שהתקבלה).
    def save_profile(self):
        data = {}
        try:
            for key, widget in self.entries.items():
                if key == "info":
                    data[key] = widget.get("1.0", "end-1c").strip()
                else:
                    data[key] = widget.get().strip()

            if any(not val for val in data.values()):
                messagebox.showwarning("חסרים פרטים", "אנא מלא את כל השדות לפני השמירה")
                return

            msg = f"UPDATE_PROFILE|{self.current_user}|{data['city']}|{data['addr']}|{data['price']}|{data['phone']}|{data['info']}"

            self.client_socket.send(msg.encode())

            resp = self.client_socket.recv(1024).decode()

            if resp == "PROFILE_UPDATED":
                messagebox.showinfo("הצלחה", "!הפרופיל עודכן בהצלחה")

            else:
                messagebox.showerror("שגיאה", "השרת לא הצליח לעדכן את הפרופיל: " + resp)

        except Exception as e:
            messagebox.showerror("שגיאה", f"תקלת תקשורת מול השרת: {e}")
            print(f"Error in save_profile: {e}")

    # טענת כניסה:
    # הפונקציה מניחה כי המורה מחובר למערכת, ש-`content_frame` מאותחל,
    # ושקיימות הפונקציות `show_teacher_home` ו-`show_schedule_builder` במחלקה. כמו כן,
    # היא מסתמכת על פורמט נתונים ספציפי מהשרת (`MY_LESSONS` עם מחרוזות מופרדות בנקודה-פסיק).
    # טענת יציאה:
    # הפונקציה מנקה את התצוגה הנוכחית ובנה טבלה ויזואלית (Grid) של מערכת השעות השבועית של המורה.
    # הטבלה מציגה את מצב כל משבצת זמן (פנוי, תפוס על ידי תלמיד, או לא מוגדר) בצבעים שונים,
    # תוך שימוש במקרא חזותי המאפשר למורה לקבל תמונת מצב מהירה על היומן שלו.
    def show_current_schedule(self):
        for w in self.content_frame.winfo_children():
            w.destroy()

        top_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
        top_frame.pack(fill="x", pady=10)

        tk.Button(top_frame, text="🏠 חזרה לדף הבית", bg="#37474F", fg="white", font=("Arial", 11, "bold"),
                  command=self.show_teacher_home).pack(side="right", padx=15)

        tk.Label(top_frame, text="היומן שלי", font=("Arial", 22, "bold"), bg=BG_COLOR, fg="#0277BD").pack(side="right",
                                                                                                          padx=10)

        tk.Button(top_frame, text="✏️ הגדר שעות פעילות חדשות", bg="#7E57C2", fg="white", font=("Arial", 12, "bold"),
                  command=self.show_schedule_builder).pack(side="left", padx=15)

        self.client_socket.send(f"GET_TEACHER_LESSONS|{self.current_user}".encode())
        resp = self.client_socket.recv(4096).decode()

        if resp.startswith("MY_LESSONS"):
            data = resp.split("|")[1]
            if not data.strip():
                tk.Label(self.content_frame, text="אין לך שעות מוגדרות כרגע ביומן.", bg=BG_COLOR,
                         font=("Arial", 14)).pack(pady=50)
                return

            lessons = data.split(";")

            schedule_data = {}
            min_hour = 24
            max_hour = 0

            for lesson in lessons:
                if lesson:
                    day, hour, student = lesson.split(",")
                    schedule_data[(day, hour)] = student
                    h_int = int(hour.split(":")[0])
                    if h_int < min_hour: min_hour = h_int
                    if h_int > max_hour: max_hour = h_int

            legend_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
            legend_frame.pack(pady=10, anchor="e", padx=20)
            tk.Label(legend_frame, text="🟢 פנוי", bg="#A5D6A7", width=10, font=("Arial", 10, "bold")).pack(side="right",
                                                                                                           padx=5)
            tk.Label(legend_frame, text="🔴 תפוס", bg="#42A5F5", width=10, font=("Arial", 10, "bold")).pack(side="right",
                                                                                                           padx=5)
            tk.Label(legend_frame, text="⚪ לא מוגדר", bg="#EEEEEE", width=10, font=("Arial", 10, "bold")).pack(
                side="right", padx=5)

            grid_frame = tk.Frame(self.content_frame, bg="white", relief="flat", highlightthickness=1,
                                  highlightbackground="#E0E0E0")
            grid_frame.pack(pady=10, padx=20)

            days = ["חמישי", "רביעי", "שלישי", "שני", "ראשון"]

            tk.Label(grid_frame, text="שעה", width=10, bg="#CFD8DC", font=("Arial", 11, "bold")).grid(
                row=0, column=5, padx=1, pady=1)

            for c, day in enumerate(days):
                tk.Label(grid_frame, text=day, width=13, bg="#BBDEFB", font=("Arial", 11, "bold")).grid(
                    row=0, column=c, padx=1, pady=1)

            for r, h in enumerate(range(min_hour, max_hour + 1)):
                hour_str = f"{h:02d}:00"

                tk.Label(grid_frame, text=hour_str, width=10, bg="#ECEFF1", font=("Arial", 10, "bold")).grid(
                    row=r + 1, column=5, padx=1, pady=1)

                for c, day in enumerate(days):
                    if (day, hour_str) in schedule_data:
                        student = schedule_data[(day, hour_str)]
                        if student == "None":
                            cell_text = "פנוי"
                            cell_bg = "#A5D6A7"
                        else:
                            cell_text = f":שיעור עם\n{student}"
                            cell_bg = "#42A5F5"
                    else:
                        cell_text = "-"
                        cell_bg = "#F5F5F5"

                    tk.Label(grid_frame, text=cell_text, width=13, height=3, bg=cell_bg,
                             font=("Arial", 9), relief="flat").grid(row=r + 1, column=c, padx=1, pady=1)

    # טענת כניסה:
    # הפונקציה מניחה כי ה-`content_frame` מאותחל וזמין,
    # וכי קיימות הפונקציות `show_teacher_home` ו-`generate_schedule_grid` במחלקה.
    # כמו כן, היא מניחה שספריית ה-`ttk` מיובאת.
    # טענת יציאה:
    # הפונקציה בונה את מסך הגדרת טווח השעות השבועי עבור המורה.
    # היא מציגה ממשק בחירה ידידותי (Combobox) המאפשר למשתמש לבחור שעת התחלה ושעת סיום מוגדרות מראש,
    # וכוללת כפתור ניווט לשלב הבא בתהליך בניית היומן.
    def show_schedule_builder(self):
        for w in self.content_frame.winfo_children(): w.destroy()

        tk.Button(self.content_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", relief="flat", padx=15,
                  command=self.show_teacher_home).pack(anchor="ne", padx=20, pady=10)

        tk.Label(self.content_frame, text="הגדרת שעות פעילות", font=("Arial", 24, "bold"),
                 bg=BG_COLOR, fg="#0277BD").pack(pady=(10, 5))

        tk.Label(self.content_frame, text="בחר את טווח השעות שבו אתה זמין ללמד בדרך כלל",
                 font=("Arial", 13), bg=BG_COLOR, fg="#546E7A").pack(pady=5)

        card = tk.Frame(self.content_frame, bg="white", padx=40, pady=40,
                        highlightthickness=1, highlightbackground="#CFD8DC")
        card.pack(pady=30, padx=50)

        style = ttk.Style()
        style.configure("TCombobox", font=("Arial", 12))

        tk.Label(card, text="טווח שעות שבועי", font=("Arial", 14, "bold"), bg="white", fg="#455A64").pack(pady=(0, 20))

        selection_frame = tk.Frame(card, bg="white")
        selection_frame.pack()

        start_container = tk.Frame(selection_frame, bg="white")
        start_container.pack(side="right", padx=20)
        tk.Label(start_container, text="משעה:", font=("Arial", 12), bg="white").pack(pady=5)

        self.start_hour_var = tk.StringVar(value="14:00")
        start_cb = ttk.Combobox(start_container, textvariable=self.start_hour_var, width=10,
                                state="readonly", font=("Arial", 12))
        start_cb['values'] = [f"{h:02d}:00" for h in range(8, 22)]
        start_cb.pack()

        end_container = tk.Frame(selection_frame, bg="white")
        end_container.pack(side="right", padx=20)
        tk.Label(end_container, text="עד שעה:", font=("Arial", 12), bg="white").pack(pady=5)

        self.end_hour_var = tk.StringVar(value="20:00")
        end_cb = ttk.Combobox(end_container, textvariable=self.end_hour_var, width=10,
                              state="readonly", font=("Arial", 12))
        end_cb['values'] = [f"{h:02d}:00" for h in range(9, 24)]
        end_cb.pack()

        next_btn = tk.Button(self.content_frame, text="המשך להגדרת ימים וחריגים ←",
                             font=("Arial", 14, "bold"), bg="#A5D6A7", fg="white",
                             padx=30, pady=12, relief="flat", cursor="hand2",
                             command=self.generate_schedule_grid)
        next_btn.pack(pady=20)

        next_btn.bind("<Enter>", lambda e: next_btn.config(bg="#219150"))
        next_btn.bind("<Leave>", lambda e: next_btn.config(bg="#27AE60"))

    # טענת כניסה:
    # הפונקציה מניחה כי נבחרו שעות תקינות במסך הקודם, שקיים חיבור סוקט פעיל מול השרת,
    # וכי קיימות הפונקציות `toggle_slot`, `show_teacher_home` ו-`show_schedule_builder` במחלקה.
    # כמו כן, היא מניחה שקיימים קבועים המגדירים צבעים
    # (`AVAILABLE_COLOR`, `UNAVAILABLE_COLOR`, `BG_COLOR`, `BTN_COLOR`).
    # טענת יציאה:
    # הפונקציה בונה רשת אינטראקטיבית (Grid) של ימים ושעות המאפשרת למורה להגדיר את זמינותו.
    # היא טוענת נתונים קיימים מהשרת (אם יש כאלו),
    # מאפשרת למורה לסמן או לבטל סימון של משבצות זמן באמצעות לחיצה (שינוי צבע),
    # ושולחת את המערכת המעודכנת לשרת לשמירה בלחיצת כפתור, תוך מתן אפשרות לחזרה למסכים קודמים.
    def generate_schedule_grid(self):
        try:
            s_str = self.start_hour_var.get().split(":")[0]
            e_str = self.end_hour_var.get().split(":")[0]
            start_h = int(s_str)
            end_h = int(e_str)
            if start_h >= end_h:
                messagebox.showerror("שגיאה", "שעת הסיום חייבת להיות אחרי שעת ההתחלה")
                return
        except:
            messagebox.showerror("שגיאה", "אנא בחר שעות תקינות")
            return

        for w in self.content_frame.winfo_children(): w.destroy()

        tk.Label(self.content_frame, text="ניהול יומן", font=("Arial", 14), bg=BG_COLOR, fg=ph_COLOR).pack(pady=5)
        tk.Label(self.content_frame, text="הכל מסומן בירוק (פנוי). לחץ על שעות כדי להסיר אותן (לבן = לא יכול ללמד).",
                 bg=BG_COLOR, fg="#555").pack()

        self.client_socket.send(f"GET_TEACHER_LESSONS|{self.current_user}".encode())
        resp = self.client_socket.recv(4096).decode()

        existing_slots = set()
        has_history = False

        if resp.startswith("MY_LESSONS"):
            data = resp.split("|")[1]
            if data:
                has_history = True
                lessons = data.split(";")
                for l in lessons:
                    if l:
                        day, hour, _ = l.split(",")
                        existing_slots.add((day, hour))

        days = ["ראשון", "שני", "שלישי", "רביעי", "חמישי"]
        hours_list = [f"{h}:00" for h in range(start_h, end_h)]

        self.schedule_buttons = {}
        self.selected_slots = set()

        grid_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
        grid_frame.pack(pady=10)

        for c, day in enumerate(days):
            tk.Label(grid_frame, text=day, width=8, bg="#BBDEFB", relief="flat").grid(row=0, column=c + 1, padx=1,
                                                                                      pady=1)
        for r, hour in enumerate(hours_list):
            tk.Label(grid_frame, text=hour, width=8, bg="#BBDEFB", relief="flat").grid(row=r + 1, column=0, padx=1,
                                                                                       pady=1)

        for r, hour in enumerate(hours_list):
            for c, day in enumerate(days):
                btn = tk.Button(grid_frame, width=8, relief="flat")
                btn.grid(row=r + 1, column=c + 1, padx=1, pady=1)

                should_be_green = False
                if not has_history:
                    should_be_green = True
                elif (day, hour) in existing_slots:
                    should_be_green = True

                if should_be_green:
                    btn.config(bg=AVAILABLE_COLOR)
                    self.selected_slots.add((day, hour))
                else:
                    btn.config(bg=UNAVAILABLE_COLOR)

                btn.config(command=lambda b=btn, d=day, h=hour: self.toggle_slot(b, d, h))
                self.schedule_buttons[(day, hour)] = btn

        def save_schedule():
            data = ";".join([f"{d},{h}" for (d, h) in self.selected_slots])
            self.client_socket.send(f"ADD_SCHEDULE|{self.current_user}|{data}".encode())
            resp = self.client_socket.recv(1024).decode()
            if resp == "SCHEDULE_ADDED":
                messagebox.showinfo("הצלחה", "השינויים נשמרו במערכת!")
                self.show_teacher_home()

        tk.Button(self.content_frame, text="שמור מערכת שעות", command=save_schedule,
                  bg=BTN_COLOR, fg="white", font=("Arial", 11, "bold"), width=20).pack(pady=10)

        bottom_nav_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
        bottom_nav_frame.pack(pady=5)

        tk.Button(bottom_nav_frame, text="🏠 חזרה לדף הבית", command=self.show_teacher_home,
                  bg=BG_COLOR, fg="black", font=("Arial", 10, "bold"), relief="flat").pack(side="right", padx=15)

        tk.Button(bottom_nav_frame, text="חזרה לבחירת שעות", command=self.show_schedule_builder,
                  bg=BG_COLOR, fg="black", font=("Arial", 10), relief="flat").pack(side="left", padx=15)

    # טענת כניסה:
    # הפונקציה מקבלת אובייקט כפתור (`btn`) ואת נתוני משבצת הזמן שהוא מייצג (יום ושעה),
    # ומניחה כי קיימים קבועים `AVAILABLE_COLOR` ו-`UNAVAILABLE_COLOR`
    # המגדירים את הצבעים, וכי קבוצה `self.selected_slots` מאותחלת במחלקה.
    # טענת יציאה:
    # הפונקציה בודקת את הצבע הנוכחי של הכפתור, משנה אותו לצבע ההפוך (פנוי/לא פנוי),
    # ובהתאם לכך מוסיפה או מסירה את משבצת הזמן מהקבוצה `self.selected_slots`,
    # ובכך מעדכנת את מצב הזמינות של המורה בזיכרון המערכת באופן מיידי.
    def toggle_slot(self, btn, day, hour):
        current_color = btn.cget("bg")
        if current_color == AVAILABLE_COLOR:
            btn.config(bg=UNAVAILABLE_COLOR)
            self.selected_slots.discard((day, hour))
        else:
            btn.config(bg=AVAILABLE_COLOR)
            self.selected_slots.add((day, hour))

    # טענת כניסה:
    # הפונקציה מניחה שמשתמש המורה מחובר, ש-`content_frame` מאותחל,
    # וכי קיימות הפונקציות `show_teacher_home` ו-`show_student_info` במחלקה.
    # היא מסתמכת על קבלת נתוני מערכת השעות מהשרת בפורמט מוגדר.
    # טענת יציאה:
    # הפונקציה בונה מסך המציג את המערכת השבועית של המורה בתוך אזור גלילה (Canvas עם Scrollbar).
    # המערכת מוצגת כטבלה המבדילה בין משבצות פנויות (ירוק),
    # משבצות תפוסות עם תלמיד (כחול - המאפשרות לחיצה לקבלת פרטי תלמיד) ומשבצות שאינן מוגדרות,
    # ובכך מספקת למורה ממשק מרוכז לניהול כלל השיעורים שלו.
    def show_teacher_lessons(self):
        for w in self.content_frame.winfo_children(): w.destroy()

        tk.Button(self.content_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", command=self.show_teacher_home).pack(anchor="ne", padx=20, pady=10)

        tk.Label(self.content_frame, text="📅 המערכת השבועית שלי", font=("Arial", 22, "bold"),
                 bg=BG_COLOR, fg="#0277BD").pack(pady=10)

        legend_frame = tk.Frame(self.content_frame, bg=BG_COLOR)
        legend_frame.pack(pady=5)
        tk.Label(legend_frame, text="🟩 פנוי", bg="#A5D6A7", fg="white", font=("Arial", 10, "bold"), width=10).pack(
            side="right", padx=5)
        tk.Label(legend_frame, text="🟦 תפוס (לחץ לפרטים)", bg="#42A5F5", fg="white", font=("Arial", 10, "bold"),
                 width=15).pack(side="right", padx=5)

        main_container = tk.Frame(self.content_frame, bg=BG_COLOR)
        main_container.pack(fill="both", expand=True, padx=20, pady=10)

        canvas = tk.Canvas(main_container, bg=BG_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)

        scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas_window = canvas.create_window((canvas.winfo_reqwidth() / 2, 0), window=scrollable_frame, anchor="n")

        def _on_canvas_resize(event):
            canvas.itemconfig(canvas_window, width=event.width)

        canvas.bind("<Configure>", _on_canvas_resize)

        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.client_socket.send(f"GET_TEACHER_LESSONS|{self.current_user}".encode())
        resp = self.client_socket.recv(4096).decode()

        lessons_data = {}
        active_hours = []

        if resp.startswith("MY_LESSONS"):
            data = resp.split("|")[1]
            if data:
                lessons = data.split(";")
                for lesson in lessons:
                    if lesson:
                        day, hour, student = lesson.split(",")
                        lessons_data[(day, hour)] = student
                        try:
                            h_int = int(hour.split(":")[0])
                            active_hours.append(h_int)
                        except:
                            pass

        if not active_hours:
            tk.Label(scrollable_frame, text="לא הגדרת שעות ביומן או שאין לך שיעורים.", bg=BG_COLOR,
                     font=("Arial", 14)).pack(pady=100)
            return

        min_h, max_h = min(active_hours), max(active_hours)

        days = ["חמישי", "רביעי", "שלישי", "שני", "ראשון"]  # סדר הפוך ל-RTL
        hours_list = [f"{h:02d}:00" for h in range(min_h, max_h + 1)]

        table_grid = tk.Frame(scrollable_frame, bg="#E0E0E0", padx=2, pady=2)
        table_grid.pack(pady=10)

        tk.Label(table_grid, text="שעה", bg="#CFD8DC", width=10, font=("Arial", 11, "bold"), pady=10).grid(row=0,
                                                                                                           column=5,
                                                                                                           padx=1,
                                                                                                           pady=1)
        for c, day in enumerate(days):
            tk.Label(table_grid, text=day, bg="#90CAF9", width=14, font=("Arial", 11, "bold"), pady=10).grid(row=0,
                                                                                                             column=c,
                                                                                                             padx=1,
                                                                                                             pady=1)

        for r, hour in enumerate(hours_list):
            tk.Label(table_grid, text=hour, bg="#ECEFF1", width=10, font=("Arial", 10, "bold"), height=3).grid(
                row=r + 1, column=5, padx=1, pady=1)

            for c, day in enumerate(days):
                if (day, hour) in lessons_data:
                    student = lessons_data[(day, hour)]
                    if student == "None":
                        tk.Label(table_grid, text="פנוי", bg="#A5D6A7", fg="white",
                                 font=("Arial", 10, "bold"), width=14, height=3).grid(row=r + 1, column=c, padx=1,
                                                                                      pady=1)
                    else:
                        btn = tk.Button(table_grid, text=f":תפוס\n{student}", bg="#42A5F5", fg="white",
                                        font=("Arial", 9, "bold"), width=14, height=3, relief="flat",
                                        command=lambda s=student: self.show_student_info(s))
                        btn.grid(row=r + 1, column=c, padx=1, pady=1)
                else:
                    tk.Label(table_grid, text="-", bg="#F5F5F5", fg="#BDBDBD", width=14, height=3).grid(row=r + 1,
                                                                                                        column=c,
                                                                                                        padx=1, pady=1)

    # טענת כניסה:
    # הפונקציה מקבלת את שם המשתמש של התלמיד (`student_user`), מניחה כי קיים חיבור סוקט פעיל מול השרת,
    # וכי השרת יחזיר תשובה בפורמט מוגדר המכיל את פרטי התלמיד (כיתה, יחידות לימוד וטלפון).
    # טענת יציאה:
    # הפונקציה מבצעת שאילתה לשרת לקבלת פרטי התלמיד,
    # ובמידה והמידע התקבל בהצלחה, היא מציגה אותו למורה באמצעות תיבת הודעה (messagebox).
    # במקרה של שגיאה או אי-מציאת נתונים, היא מציגה הודעת שגיאה מתאימה.
    def show_student_info(self, student_user):
        try:
            self.client_socket.send(f"GET_STUDENT_DETAILS|{student_user}".encode())
            resp = self.client_socket.recv(1024).decode()

            if resp.startswith("STUDENT_DETAILS"):
                parts = resp.split("|")
                grade = parts[1]
                units = parts[2]
                phone = parts[3]

                info_text = f"כיתה: {grade}\nיחידות לימוד: {units}\nטלפון: {phone}"
                messagebox.showinfo(f"פרטי התלמיד - {student_user}", info_text)
            else:
                messagebox.showerror("שגיאה", "לא נמצאו פרטים עבור תלמיד זה.")
        except:
            messagebox.showerror("שגיאה", "שגיאת תקשורת מול השרת.")


    # ------------------ STUDENT AREA ------------------
    # טענת כניסה:
    # הפונקציה מניחה כי המשתמש (תלמיד) מחובר למערכת, ש-`main_frame` מאותחל,
    # ושקיימות במחלקה הפונקציות `clear_frame`, `show_student_profile` ו-`show_student_home`.
    # היא מניחה גם את קיומם של משתנים גלובליים או קבועים כמו `ph_COLOR` ו-`BG_COLOR`.
    # טענת יציאה:
    # הפונקציה מאתחלת את ה-Dashboard של התלמיד,
    # בונה מבנה הכולל כותרת ואזור תוכן בעל יכולת גלילה (Canvas עם Scrollbar),
    # ומבצעת בדיקה מול השרת האם פרופיל התלמיד הושלם. במידה והפרופיל לא הושלם,
    # המשתמש מופנה למסך השלמת הפרטים; אחרת, הוא מופנה למסך הבית של התלמיד.
    def build_student_dashboard(self):
        self.clear_frame()

        header = tk.Frame(self.main_frame, bg=ph_COLOR, pady=10)
        header.pack(fill="x")
        tk.Label(header, text=f"Easy Sched - שלום {self.current_user}", font=("Arial", 16, "bold"), bg=ph_COLOR,
                 fg="white").pack()


        container = tk.Frame(self.main_frame, bg=BG_COLOR)
        container.pack(fill="both", expand=True, pady=10)

        canvas = tk.Canvas(container, bg=BG_COLOR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)

        self.scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas_frame = canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        def configure_canvas(event):
            canvas.itemconfig(canvas_frame, width=event.width)

        canvas.bind("<Configure>", configure_canvas)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        try:
            self.client_socket.send(f"GET_MY_STUDENT_PROFILE|{self.current_user}".encode())
            profile_resp = self.client_socket.recv(4096).decode()

            is_profile_complete = False

            if profile_resp.startswith("MY_STUDENT_DATA"):
                parts = profile_resp.split("|")
                if len(parts) > 1 and parts[1].strip():
                    vals = parts[1].split("^")
                    if len(vals) == 3 and all(val.strip() != "" for val in vals):
                        is_profile_complete = True

            if not is_profile_complete:
                messagebox.showinfo("ברוך הבא!",
                                    "כדי להתחיל לקבוע שיעורים, עליך להשלים את פרטי הפרופיל שלך (כיתה, יחידות וטלפון).")
                self.show_student_profile()
            else:
                self.show_student_home()

        except Exception as e:
            print(f"Error in student dashboard redirection: {e}")
            self.show_student_home()

    # טענת כניסה:
    # הפונקציה מניחה כי המשתמש (תלמיד) מחובר, ש-`scrollable_frame` מאותחל וזמין,
    # וכי קיימות הפונקציות `show_student_home` ו-`cancel_lesson` במחלקה.
    # היא מסתמכת על פורמט נתונים מהשרת המכיל את רשימת השיעורים המוזמנים של התלמיד.
    # טענת יציאה:
    # הפונקציה מנקה את התוכן הקיים ב-`scrollable_frame` ובונה רשימה של כרטיסי מידע (Cards),
    # כאשר כל כרטיס מציג את פרטי השיעור (שם המורה, יום ושעה) ומספק כפתור אינטראקטיבי לביטול השיעור.
    # במידה ולא קיימים שיעורים, מוצגת הודעה מתאימה למשתמש.
    def show_my_booked_lessons(self):
        for w in self.scrollable_frame.winfo_children(): w.destroy()

        tk.Button(self.scrollable_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", command=self.show_student_home).pack(anchor="ne", padx=20, pady=10)

        tk.Label(self.scrollable_frame, text="השיעורים שלי", font=("Arial", 22, "bold"),
                 bg=BG_COLOR, fg="#0277BD").pack(pady=15)

        self.client_socket.send(f"GET_STUDENT_LESSONS|{self.current_user}".encode())
        resp = self.client_socket.recv(4096).decode()

        if resp.startswith("STUDENT_LESSONS_DATA"):
            data_str = resp.split("|")[1]
            if not data_str:
                tk.Label(self.scrollable_frame, text="לא הזמנת שיעורים עדיין.",
                         font=("Arial", 14), bg=BG_COLOR).pack(pady=20)
                return

            lessons = data_str.split(";")
            for lesson in lessons:
                if lesson:
                    teacher, day, hour = lesson.split(",")

                    card = tk.Frame(self.scrollable_frame, bg="white", relief="flat",
                                    highlightbackground="#E0E0E0", highlightthickness=1, pady=15, padx=20)
                    card.pack(fill="x", pady=10, padx=40)

                    info_frame = tk.Frame(card, bg="white")
                    info_frame.pack(side="right", fill="y")

                    tk.Label(info_frame, text=f"{teacher} : שיעור עם ", bg="white",
                             font=("Arial", 16, "bold"), fg="#2C3E50").pack(anchor="e")

                    time_details = f"יום {day} בשעה {hour}"
                    tk.Label(info_frame, text=time_details, bg="white",
                             font=("Arial", 13), fg="#7F8C8D").pack(anchor="e", pady=2)

                    btn_cancel = tk.Button(card, text="❌ ביטול שיעור", font=("Arial", 10, "bold"),
                                           bg="#FFEBEE", fg="#C62828", relief="flat", padx=15, pady=8,
                                           command=lambda t=teacher, d=day, h=hour: self.cancel_lesson(t, d, h))
                    btn_cancel.pack(side="left", pady=5)

                    btn_cancel.bind("<Enter>", lambda e, b=btn_cancel: b.config(bg="#EF9A9A"))
                    btn_cancel.bind("<Leave>", lambda e, b=btn_cancel: b.config(bg="#FFEBEE"))

    # טענת כניסה:
    # הפונקציה מקבלת את פרטי השיעור (שם המורה, יום ושעה)
    # ומניחה כי קיים חיבור סוקט פעיל מול השרת, וכי המשתמש הנוכחי `self.current_user` מזוהה.
    # טענת יציאה:
    # הפונקציה מציגה תיבת אישור למשתמש (Yes/No). במידה והמשתמש אישר,
    # היא שולחת בקשת ביטול לשרת ומעדכנת את ממשק המשתמש בהתאם לתגובת השרת
    # (רענון רשימת השיעורים בהצלחה או הצגת שגיאה במידה והביטול נכשל).
    def cancel_lesson(self, teacher, day, hour):
        confirm = messagebox.askyesno("ביטול שיעור", f"? {teacher} האם אתה בטוח שברצונך לבטל את השיעור עם ")
        if confirm:
            msg = f"CANCEL_LESSON|{teacher}|{day}|{hour}|{self.current_user}"
            self.client_socket.send(msg.encode())
            resp = self.client_socket.recv(1024).decode()
            if resp == "CANCEL_SUCCESS":
                messagebox.showinfo("בוצע", "השיעור בוטל בהצלחה")
                self.show_my_booked_lessons()
            else:
                messagebox.showerror("שגיאה", "לא ניתן לבטל את השיעור")

    # טענת כניסה:
    # הפונקציה מניחה כי המשתמש (תלמיד) מחובר למערכת, ש-`scrollable_frame` מאותחל וזמין,
    # ושקיימות הפונקציות `load_all_teachers`, `show_my_booked_lessons`, `show_student_profile` ו-`build_login_screen` במחלקה.
    # טענת יציאה:
    # הפונקציה מנקה את התוכן הקיים ב-`scrollable_frame` ומציגה את תפריט הניווט הראשי של התלמיד.
    # התפריט כולל כותרת מזמינה ושלושה כפתורי פעולה מרכזיים המאפשרים למשתמש לחפש מורים,
    # לצפות בשיעורים שקבע או לערוך את הפרופיל האישי שלו, בצירוף כפתור התנתקות מהמערכת.
    def show_student_home(self):
        for w in self.scrollable_frame.winfo_children(): w.destroy()

        tk.Label(self.scrollable_frame, text="?מה תרצה לעשות",
                 font=("Arial", 24, "bold"), bg=BG_COLOR, fg="#0277BD").pack(pady=40)

        buttons_frame = tk.Frame(self.scrollable_frame, bg=BG_COLOR)
        buttons_frame.pack(pady=10)

        btn_style = {"font": ("Arial", 16, "bold"), "width": 22, "fg": "white"}

        tk.Button(buttons_frame, text="🔍 מצא מורה", bg="#0D47A1",
                  command=self.load_all_teachers, **btn_style).pack(pady=15, ipady=8)

        tk.Button(buttons_frame, text="📅 השיעורים שלי", bg="#1565C0",
                  command=self.show_my_booked_lessons, **btn_style).pack(pady=15, ipady=8)

        tk.Button(buttons_frame, text="👤 הפרופיל שלי", bg="#1E88E5",
                  command=self.show_student_profile, **btn_style).pack(pady=15, ipady=8)

        tk.Button(self.scrollable_frame, text="התנתק", font=("Arial", 14, "bold"), fg="white", bg="#546E7A", width=15,
                  command=self.build_login_screen).pack(pady=50, ipady=5)

    # טענת כניסה:
    # הפונקציה מניחה כי המשתמש (תלמיד) מחובר,
    # ש-`scrollable_frame` מאותחל וזמין, וכי קיימות הפונקציות `show_student_home` במחלקה.
    # היא מסתמכת על שימוש בספריית ה-`ttk` עבור רכיבי ה-Combobox.
    # טענת יציאה:
    # הפונקציה מנקה את התוכן הקיים ב-`scrollable_frame` ובונה מסך לעריכת פרופיל התלמיד.
    # המסך כולל שדות בחירה (כיתה, יחידות לימוד) ושדה קלט לטלפון,
    # טוען נתונים קיימים מהשרת (אם קיימים), ומספק כפתור אינטראקטיבי לשמירת העדכונים בשרת.
    # עם הצלחה בעדכון, המשתמש מוחזר לדף הבית של התלמיד.
    def show_student_profile(self):
        for w in self.scrollable_frame.winfo_children(): w.destroy()

        tk.Button(self.scrollable_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", command=self.show_student_home).pack(anchor="ne", padx=20, pady=10)

        tk.Label(self.scrollable_frame, text="👤 הפרופיל שלי", font=("Arial", 26, "bold"),
                 bg=BG_COLOR, fg="#0277BD").pack(pady=(10, 20))

        profile_card = tk.Frame(self.scrollable_frame, bg="white", relief="flat",
                                highlightbackground="#E0E0E0", highlightthickness=1, padx=40, pady=30)
        profile_card.pack(pady=10, padx=50, fill="x")

        lbl_style = {"bg": "white", "font": ("Arial", 14, "bold"), "fg": "#455A64"}
        entry_font = ("Arial", 13)

        tk.Label(profile_card, text="🎓 ?באיזו כיתה את/ה", **lbl_style).pack(anchor="e", pady=(0, 5))
        self.grade_var = tk.StringVar()
        cb_grade = ttk.Combobox(profile_card, textvariable=self.grade_var, state="readonly",
                                font=entry_font, width=25)
        cb_grade['values'] = ("'ז", "'ח", "'ט", "'י", "י''א", "י''ב")
        cb_grade.pack(pady=(0, 20), ipady=5)

        tk.Label(profile_card, text="📐 :יחידות לימוד מתמטיקה", **lbl_style).pack(anchor="e", pady=(0, 5))
        self.units_var = tk.StringVar()
        cb_units = ttk.Combobox(profile_card, textvariable=self.units_var, state="readonly",
                                font=entry_font, width=25)
        cb_units['values'] = ("לא רלוונטי (חטיבת ביניים)", "3", "4", "5")
        cb_units.pack(pady=(0, 20), ipady=5)

        tk.Label(profile_card, text="📞 :מספר טלפון ליצירת קשר", **lbl_style).pack(anchor="e", pady=(0, 5))
        e_phone = tk.Entry(profile_card, font=entry_font, width=27, justify="center",
                           highlightthickness=1, highlightbackground="#CFD8DC", relief="flat")
        e_phone.pack(pady=(0, 10), ipady=8)

        try:
            self.client_socket.send(f"GET_MY_STUDENT_PROFILE|{self.current_user}".encode())
            resp = self.client_socket.recv(4096).decode()
            if resp.startswith("MY_STUDENT_DATA"):
                vals = resp.split("|")[1].split("^")
                if len(vals) == 3:
                    self.grade_var.set(vals[0])
                    self.units_var.set(vals[1])
                    e_phone.insert(0, vals[2])
        except:
            pass

        def save():
            grade = self.grade_var.get()
            units = self.units_var.get()
            phone = e_phone.get()

            if not grade or not units or not phone.strip():
                messagebox.showwarning("חסרים פרטים", "אנא מלא את כל השדות כדי שנוכל לעדכן את הפרופיל")
                return

            msg = f"UPDATE_STUDENT_PROFILE|{self.current_user}|{grade}|{units}|{phone}"

            try:
                self.client_socket.send(msg.encode())
                resp = self.client_socket.recv(1024).decode()

                if resp == "STUDENT_PROFILE_UPDATED":
                    messagebox.showinfo("הצלחה!", "הפרופיל שלך עודכן בהצלחה")
                    self.show_student_home()
                else:
                    messagebox.showerror("שגיאה", "לא הצלחנו לשמור את השינויים. נסה שוב מאוחר יותר")
            except Exception as e:
                messagebox.showerror("שגיאה", "תקלת תקשורת מול השרת")

        btn_save = tk.Button(self.scrollable_frame, text="💾 שמור את כל השינויים", command=save,
                             bg="#00897B", fg="white", font=("Arial", 14, "bold"),
                             width=25, pady=12, relief="flat")
        btn_save.pack(pady=30)

        btn_save.bind("<Enter>", lambda e: btn_save.config(bg="#00695C"))
        btn_save.bind("<Leave>", lambda e: btn_save.config(bg="#00897B"))

    # טענת כניסה:
    # הפונקציה מניחה כי ה-`scrollable_frame` מאותחל,
    # שהחיבור לשרת פעיל, ושהפונקציות `show_student_home` ו-`create_teacher_card` קיימות במחלקה.
    # היא מסתמכת על פרוטוקול תקשורת שבו השרת מחזיר רשימת מורים בפורמט מחרוזת המופרדת בנקודה-פסיק (`;`) לכל מורה,
    # וסימן גג (`^`) בין הפרטים של אותו מורה.
    # טענת יציאה:
    # הפונקציה מנקה את התצוגה הנוכחית, פונה לשרת לקבלת רשימת המורים, מעבדת את המידע שהתקבל,
    # ועבור כל מורה היא מפעילה את הפונקציה `create_teacher_card` כדי לייצר כרטיס תצוגה גרפי,
    # או מציגה הודעה במידה ולא נמצאו מורים.
    def load_all_teachers(self):
        for w in self.scrollable_frame.winfo_children():
            w.destroy()

        tk.Button(self.scrollable_frame, text="🏠 חזור לדף הבית", font=("Arial", 11, "bold"),
                  bg="#37474F", fg="white", command=self.show_student_home).pack(anchor="ne", padx=20, pady=10)

        tk.Label(self.scrollable_frame, text="מצא מורה פרטי", font=("Arial", 24, "bold"),
                 bg=BG_COLOR, fg="#0277BD").pack(pady=15)

        self.client_socket.send("GET_ALL_TEACHERS".encode())
        resp = self.client_socket.recv(8192).decode()

        if resp.startswith("ALL_TEACHERS"):
            data_str = resp.split("|")[1]
            if not data_str:
                tk.Label(self.scrollable_frame, text="לא נמצאו מורים במערכת",
                         font=("Arial", 14), bg=BG_COLOR).pack(pady=20)
                return

            teachers_list = data_str.split(";")
            for t_str in teachers_list:
                if t_str:
                    details = t_str.split("^")
                    self.create_teacher_card(details)

    # טענת כניסה:
    # הפונקציה מקבלת רשימה (`details`)
    # המכילה את פרטי המורה (שם משתמש, עיר, כתובת, מחיר, טלפון, ומידע אישי).
    # היא מניחה ש-`self.scrollable_frame` מאותחל
    # ושקיימת פונקציה `show_teacher_slots` במחלקה שאליה יופנה המשתמש בלחיצה על כפתור השריון.
    # טענת יציאה:
    # הפונקציה מייצרת רכיב ממשק (`Frame`) מעוצב ככרטיס (Card) המציג את כל פרטי המורה שנשלחו אליה בצורה מאורגנת וקריאה.
    # הכרטיס כולל כותרת עם שם המורה והמחיר, גוף עם פרטי הקשר והביוגרפיה,
    # וכפתור אינטראקטיבי שמאפשר לתלמיד לעבור למסך שבו יוכל לראות את זמינות המורה ולשריין שיעור.
    def create_teacher_card(self, details):
        t_user, t_city, t_addr, t_price, t_phone, t_info = details
        card = tk.Frame(self.scrollable_frame, bg="white", relief="flat",
                        highlightbackground="#E0E0E0", highlightthickness=1)
        card.pack(fill="x", pady=12, padx=30)

        header = tk.Frame(card, bg="#F5F5F5", pady=10)
        header.pack(fill="x")

        tk.Label(header, text=f"👨‍🏫 {t_user}", font=("Arial", 18, "bold"),
                 bg="#F5F5F5", fg="#2C3E50").pack(side="right", padx=15)

        tk.Label(header, text=f"{t_price} ₪ / שיעור", font=("Arial", 14, "bold"),
                 bg="#F5F5F5", fg="#2E7D32").pack(side="left", padx=15)

        content = tk.Frame(card, bg="white", padx=20, pady=15)
        content.pack(fill="x")

        tk.Label(content, text=f"📍 עיר: {t_city}", font=("Arial", 12), bg="white", fg="#455A64").pack(anchor="e",
                                                                                                      pady=2)
        tk.Label(content, text=f"📍 כתובת: {t_addr}", font=("Arial", 12), bg="white", fg="#455A64").pack(anchor="e",
                                                                                                      pady=2)
        tk.Label(content, text=f"📞 טלפון: {t_phone}", font=("Arial", 12), bg="white", fg="#455A64").pack(anchor="e",
                                                                                                         pady=2)

        info_text = tk.Label(content, text=f"📝 קצת עלי: {t_info}", font=("Arial", 11, "italic"),
                             bg="white", fg="#7F8C8D", wraplength=500, justify="right")
        info_text.pack(anchor="e", pady=8)

        btn = tk.Button(card, text="📅 צפייה ביומן ושריון שיעור", font=("Arial", 12, "bold"),
                        bg="#0288D1", fg="white", relief="flat", padx=20, pady=10,
                        command=lambda: self.show_teacher_slots(t_user))
        btn.pack(pady=(0, 20))

        btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#0277BD"))
        btn.bind("<Leave>", lambda e, b=btn: b.config(bg="#0288D1"))

    # טענת כניסה:
    # הפונקציה מקבלת שם משתמש של מורה (`t_user`),
    # ומניחה כי קיימת הפונקציה `book_lesson` במחלקה, וכי הקבועים `BG_COLOR` ו-`ph_COLOR` מוגדרים.
    # כמו כן, היא מניחה שחיבור הסוקט פעיל ומסוגל לשלוף נתונים בפורמט צפוי.
    # טענת יציאה:
    # הפונקציה יוצרת חלון (`Toplevel`) חדש המציג יומן אינטראקטיבי של המורה הנבחר בתוך אזור גלילה.
    # היא מעבדת את נתוני הזמינות מהשרת ומציגה אותם בטבלה,
    # כאשר כל משבצת זמן פנויה מוצגת ככפתור "הזמן" המאפשר לתלמיד לבצע הזמנת שיעור.
    # במידה ואין זמנים פנויים, מוצגת הודעה מתאימה.
    def show_teacher_slots(self, t_user):
        win = tk.Toplevel(self.root)
        win.title(f"Easy Sched - יומן של {t_user}")
        win.geometry("550x550")
        win.configure(bg=BG_COLOR)

        tk.Label(win, text=f"לחץ על שעה ירוקה להזמנה", font=("Arial", 12, "bold"),
                 bg=BG_COLOR, fg=ph_COLOR).pack(pady=10)

        main_container = tk.Frame(win, bg=BG_COLOR)
        main_container.pack(fill="both", expand=True, padx=10, pady=5)

        canvas = tk.Canvas(main_container, bg=BG_COLOR)
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.client_socket.send(f"GET_TEACHER_LESSONS|{t_user}".encode())
        resp = self.client_socket.recv(4096).decode()

        available_slots = set()
        active_hours = []

        if resp.startswith("MY_LESSONS"):
            data = resp.split("|")[1]
            if data:
                lessons = data.split(";")
                for lesson in lessons:
                    if lesson:
                        day, hour, student = lesson.split(",")
                        if student == "None":
                            available_slots.add((day, hour))
                            try:
                                h_int = int(hour.split(":")[0])
                                active_hours.append(h_int)
                            except:
                                pass

        if not available_slots:
            tk.Label(scrollable_frame, text="המורה לא פתח שעות עדיין או שהכל תפוס", bg=BG_COLOR,
                     font=("Arial", 11)).pack(pady=50, padx=20)
            return

        min_h = min(active_hours)
        max_h = max(active_hours)

        days = ["חמישי", "רביעי", "שלישי", "שני", "ראשון"]
        hours_list = [f"{h:02d}:00" for h in range(min_h, max_h + 1)]

        for c, day in enumerate(days):
            tk.Label(scrollable_frame, text=day, bg="#90CAF9", width=10, relief="flat",
                     font=("Arial", 10, "bold")).grid(
                row=0, column=c, padx=1, pady=1)

        tk.Label(scrollable_frame, text="שעה", bg="#90CAF9", width=8, relief="flat", font=("Arial", 10, "bold")).grid(
            row=0, column=5, padx=1, pady=1)

        for r, hour in enumerate(hours_list):
            tk.Label(scrollable_frame, text=hour, bg="#E1F5FE", width=8, font=("Arial", 9, "bold")).grid(row=r + 1,
                                                                                                         column=5,
                                                                                                         padx=1, pady=1)

            for c, day in enumerate(days):
                if (day, hour) in available_slots:
                    btn = tk.Button(scrollable_frame, text="הזמן", bg="#66BB6A", fg="white", font=("Arial", 9, "bold"),
                                    width=9, height=1,
                                    command=lambda d=day, h=hour, w=win: self.book_lesson(t_user, d, h, w))
                    btn.grid(row=r + 1, column=c, padx=1, pady=1)
                else:
                    lbl = tk.Label(scrollable_frame, text="-", bg="#F5F5F5", width=10, height=1, fg="#AAA")
                    lbl.grid(row=r + 1, column=c, padx=1, pady=1)

    # טענת כניסה:
    # הפונקציה מקבלת את פרטי השיעור המבוקש ואת החלון הנוכחי (window) לסגירה.
    # היא מניחה כי קיים חיבור סוקט פעיל מול השרת, וכי המשתמש מזוהה.
    # טענת יציאה:
    # הפונקציה מוודאת תחילה שפרופיל התלמיד מלא ותקין (שולפת נתונים מהשרת).
    # אם הפרופיל תקין, היא שולחת בקשת הזמנת שיעור לשרת.
    # במקרה של הצלחה, היא מעדכנת את התלמיד, סוגרת את חלון הזמינות ומרעננת את רשימת המורים,
    # במקרה של כישלון (פרופיל חסר או שהשיעור נתפס), היא מציגה הודעת שגיאה מתאימה.
    def book_lesson(self, teacher, day, hour, window):
        try:
            self.client_socket.send(f"GET_MY_STUDENT_PROFILE|{self.current_user}".encode())
            profile_resp = self.client_socket.recv(4096).decode()

            is_profile_valid = False

            if profile_resp.startswith("MY_STUDENT_DATA"):
                parts = profile_resp.split("|")
                if len(parts) > 1 and parts[1].strip():
                    vals = parts[1].split("^")
                    if len(vals) == 3 and vals[0] and vals[1] and vals[2]:
                        is_profile_valid = True

            if not is_profile_valid:
                messagebox.showerror("פרופיל לא שלם",
                                     "עליך לעדכן את פרטי הפרופיל שלך (כיתה, יחידות וטלפון) לפני קביעת שיעור.")
                window.destroy()
                self.show_student_profile()
                return

        except Exception as e:
            messagebox.showerror("שגיאה", "תקלה בבדיקת נתוני הפרופיל מול השרת.")
            return

        msg = f"BOOK_LESSON_COORD|{teacher}|{day}|{hour}|{self.current_user}"
        self.client_socket.send(msg.encode())
        resp = self.client_socket.recv(1024).decode()

        if resp == "BOOK_SUCCESS":
            messagebox.showinfo("אישור", "השיעור הוזמן בהצלחה! תוכלו לצפות בכל השיעורים בחלונית 'השיעורים שלי' ")
            window.destroy()
            self.load_all_teachers()
        else:
            messagebox.showerror("שגיאה", "השיעור נתפס כבר או שיש תקלה")


if __name__ == "__main__":
    root = tk.Tk()
    app = SchoolClient(root)
    root.mainloop()