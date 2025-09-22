import datetime
import uuid
from flask import Blueprint, current_app, render_template, request, redirect, url_for

pages = Blueprint("habits", __name__, template_folder="templates", static_folder="static")

@pages.context_processor
def add_cal_date_range():
    def date_range(start: datetime.datetime):
        dates = [start + datetime.timedelta(days=diff) for diff in range(-3, 4)]
        return dates
    return {'date_range': date_range}


def today_at_midnight():
    today = datetime.datetime.today()
    return datetime.datetime(today.year, today.month, today.day) # by default, time, minute, second and microsecond are 0




@pages.route('/add', methods=['GET', 'POST'])
def add_habit():
    date_str = request.args.get('date')
    today = today_at_midnight()
    if request.method == "POST":
        # Use date from form if provided, else today
        form_date_str = request.form.get("input__date")
        if form_date_str:
            selected_date = datetime.datetime.fromisoformat(form_date_str)
        else:
            selected_date = today
        current_app.db.habits.insert_one(
            {"_id": uuid.uuid4().hex, "added": selected_date, "name": request.form.get("habit")})
    else:
        if date_str:
            selected_date = datetime.datetime.fromisoformat(date_str)
        else:
            selected_date = today
    return render_template(
        'add_habit.html', 
        title='Habit Tracker - Add Habit',
        selected_date=selected_date,
    )


@pages.post("/complete")
def complete():
    date_string = request.form.get("date")
    habit_id = request.form.get("habitID")
    date = datetime.datetime.fromisoformat(date_string)
    current_app.db.completions.insert_one({'date': date, 'habitID': habit_id})
    return redirect(url_for('habits.index', date=date_string))

# Route to uncomplete a habit
@pages.post("/uncomplete")
def uncomplete():
    date_string = request.form.get("date")
    habit_id = request.form.get("habitID")
    date = datetime.datetime.fromisoformat(date_string)
    completion = current_app.db.completions.find_one({'date': date, 'habitID': habit_id})
    if completion:
        current_app.db.completions.delete_one({'_id': completion['_id']})
    return redirect(url_for('habits.index', date=date_string))

@pages.route('/')
def index():
    date_str = request.args.get('date')
    if date_str:
        selected_date = datetime.datetime.fromisoformat(date_str)
    else:
        selected_date = today_at_midnight()


    habits_on_date = current_app.db.habits.find({"added": {"$lte": selected_date}, "deleted": {"$not": {"$lte": selected_date}}})
    completions = []
    for habit in current_app.db.completions.find({"date": selected_date}):
        if "habitID" in habit:
            completions.append(habit["habitID"])
        elif "habit" in habit:
            completions.append(habit["habit"])

    return render_template(
        'index.html',
        habits=habits_on_date, 
        title='Habit Tracker - Home', 
        selected_date=selected_date,
        completions=completions,
    )

@pages.route("/delete_habit", methods=["POST"])
def delete_habit():
    habit_id = request.form.get("habit_id")
    delete_option = request.form.get("delete_option")
    date_str = request.form.get("date")
    selected_date = datetime.datetime.fromisoformat(date_str)

    if delete_option == "forward":
        current_app.db.habits.update_one({"_id": habit_id}, {"$set": {"deleted": selected_date}})
    elif delete_option == "all":
        current_app.db.habits.delete_one({"_id": habit_id})
        current_app.db.completions.delete_many({"habitID": habit_id})

    return redirect(url_for("habits.index", date=date_str))
