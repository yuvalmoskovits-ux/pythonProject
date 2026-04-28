
# טענת כניסה:
# המחלקה מקבלת את נתוני השיעור הבסיסיים: יום (`day`), שעה (`hour`), ושם תלמיד אופציונלי (`student_name`).
# היא מניחה שהנתונים מסופקים בפורמט מחרוזות תקין המייצג זמן,
# ושהערך "None" (כמחרוזת) מועבר במידה ואין תלמיד רשום, כדי לשמור על עקביות עם הפרוטוקול מול השרת.
# טענת יציאה:
# המחלקה יוצרת אובייקט שמנהל את הסטטוס העדכני של משבצת הזמן.
# היא מבצעת לוגיקה פנימית המבחינה בין שיעור פנוי לתפוס ומספקת ייצוג טקסטואלי ברור של מצב השיעור,
# ובכך מאפשרת לממשקים אחרים במערכת (כמו ה-GUI) לקבל החלטות על בסיס הסטטוס שלה.
class Lesson:

    def __init__(self, day, hour, student_name=None):
        self.day = day
        self.hour = hour
        self.student_name = student_name

    def is_booked(self):
        return self.student_name is not None and self.student_name != "None"

    def __str__(self):
        status = f"Booked by {self.student_name}" if self.is_booked() else "Available"
        return f"{self.day} {self.hour}: {status}"

# טענת כניסה:
# המחלקה מקבלת שני פרמטרים בסיסיים: username (שם המשתמש) ו-role (תפקיד המשתמש במערכת, למשל "Teacher" או "Student").
# היא מניחה שהערכים הללו מסופקים כסוגי מחרוזת (string) תקינים ושהם מייצגים ישות קיימת או מוגדרת במערכת.
# טענת יציאה:
# המחלקה יוצרת אובייקט המייצג משתמש במערכת,
# ומספקת מתודה (get_info) המאפשרת שליפת תמצית המידע על המשתמש בפורמט טקסטואלי אחיד וקריא,
# ובכך מאפשרת לשאר חלקי המערכת לזהות את המשתמש הנוכחי ולהתאים את הרשאותיו או תצוגת הממשק עבורו.
class User:

    def __init__(self, username, role):
        self.username = username
        self.role = role

    def get_info(self):
        return f"User: {self.username}, Role: {self.role}"

# טענת כניסה:
# המחלקה מקבלת שם משתמש (username), ועבור פרטי המורה האופציונליים (city, price) היא מניחה שסופקו מחרוזות תקינות.
# בנוסף, היא מניחה שהמערכת מאתחלת את ה-role כ-"Teacher" באופן אוטומטי דרך הקריאה ל-super().
# טענת יציאה:
# המחלקה יוצרת אובייקט מורה המכיל את פרטי הקשר שלו ורשימת שיעורים (schedule) שמתעדכנת לאורך זמן.
# היא מבצעת ניהול של יומן השיעורים, המאפשר הוספת שיעורים חדשים ושליפת הסטטוס של כל משבצת זמן ספציפית
# (מי התלמיד הרשום או האם השיעור פנוי), ובכך היא מהווה שכבת לוגיקה עסקית המקשרת בין המורה למערכת ההזמנות.
class Teacher(User):

    def __init__(self, username, city="Unknown", price="0"):
        super().__init__(username, "Teacher")
        self.city = city
        self.price = price
        self.schedule = []

    def add_lesson(self, lesson_obj):
        self.schedule.append(lesson_obj)

    def get_lesson_status(self, day, hour):
        for lesson in self.schedule:
            if lesson.day == day and lesson.hour == hour:
                return lesson.student_name
        return None