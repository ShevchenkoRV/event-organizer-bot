# Консольний чат-бот "Організатор подій" (варіант 1)
import json
import os
from datetime import datetime, date, timedelta

# файл з подіями лежить поруч із програмою
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.json")
DEFAULT_DURATION = 60  # хвилин, якщо тривалість не вказана


# ---------- робота з файлом ----------
def load_events():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        # зберігаємо копію, щоб не затерти пошкоджені дані
        os.replace(DATA_FILE, DATA_FILE + ".bak")
        print("Файл з подіями пошкоджений, його копія: events.json.bak")
        return []


def save_events(events):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(events, file, ensure_ascii=False, indent=4)


# ---------- введення з перевіркою ----------
def input_text(prompt, current=None):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if current is not None:  # при редагуванні Enter залишає старе значення
            return current
        print("Поле не може бути порожнім.")


def input_date(prompt, current=None):
    while True:
        value = input_text(prompt, current)
        try:
            return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("Неправильна дата. Формат: YYYY-MM-DD")


def input_time(prompt, current=None):
    while True:
        value = input_text(prompt, current)
        try:
            return datetime.strptime(value, "%H:%M").strftime("%H:%M")
        except ValueError:
            print("Неправильний час. Формат: HH:MM")


def input_duration(prompt, current):
    while True:
        value = input(prompt).strip()
        if not value:
            return current
        if value.isdecimal() and int(value) > 0:
            return int(value)
        print("Введіть ціле число хвилин, більше за 0.")


# ---------- допоміжні функції ----------
def get_start(event):
    return datetime.strptime(event["date"] + " " + event["time"], "%Y-%m-%d %H:%M")


def get_end(event):
    return get_start(event) + timedelta(minutes=event["duration"])


def print_events(events):
    if not events:
        print("Подій не знайдено.")
        return
    for event in sorted(events, key=get_start):
        print(f"[{event['id']}] {event['date']} {event['time']}-{get_end(event):%H:%M} "
              f"| {event['title']} ({event['category']})")


def check_conflicts(events, new_event):
    # дві події перетинаються, якщо кожна починається раніше, ніж закінчується інша
    conflicts = []
    for event in events:
        if event["id"] != new_event["id"]:
            if get_start(new_event) < get_end(event) and get_start(event) < get_end(new_event):
                conflicts.append(event)
    if conflicts:
        print("УВАГА! Подія перетинається з такими:")
        print_events(conflicts)


def find_by_id(events):
    value = input("Номер події: ").strip()
    for event in events:
        if str(event["id"]) == value:
            return event
    print("Події з таким номером немає.")
    return None


# ---------- команди ----------
def greet(events):
    print("Привіт! Я бот-організатор подій. Напиши 'допомога', щоб побачити команди.")


def show_help(events):
    print("Доступні команди:")
    for name, (_, description) in COMMANDS.items():
        print(f"  {name} - {description}")
    print("  вийти - завершити роботу")


def add_event(events):
    new_id = max((event["id"] for event in events), default=0) + 1
    event = {
        "id": new_id,
        "title": input_text("Назва: "),
        "date": input_date("Дата (YYYY-MM-DD): "),
        "time": input_time("Час початку (HH:MM): "),
        "category": input_text("Категорія або опис: "),
        "duration": input_duration("Тривалість у хвилинах (Enter - 60): ", DEFAULT_DURATION),
    }
    check_conflicts(events, event)
    events.append(event)
    save_events(events)
    print("Подію додано.")


def edit_event(events):
    print_events(events)
    event = find_by_id(events)
    if event is None:
        return
    print("Enter - залишити без змін.")
    event["title"] = input_text(f"Назва [{event['title']}]: ", event["title"])
    event["date"] = input_date(f"Дата [{event['date']}]: ", event["date"])
    event["time"] = input_time(f"Час [{event['time']}]: ", event["time"])
    event["category"] = input_text(f"Категорія [{event['category']}]: ", event["category"])
    event["duration"] = input_duration(f"Тривалість [{event['duration']}]: ", event["duration"])
    check_conflicts(events, event)
    save_events(events)
    print("Подію оновлено.")


def delete_event(events):
    print_events(events)
    event = find_by_id(events)
    if event is not None:
        events.remove(event)
        save_events(events)
        print("Подію видалено.")


def show_week(events):
    # тиждень з понеділка по неділю
    monday = date.today() - timedelta(days=date.today().weekday())
    sunday = monday + timedelta(days=6)
    print(f"Тиждень {monday} - {sunday}:")
    print_events([e for e in events if monday <= get_start(e).date() <= sunday])


def filter_by_date(events):
    day = input_date("Дата (YYYY-MM-DD): ")
    print_events([e for e in events if e["date"] == day])


def filter_by_period(events):
    first = input_date("Початок періоду: ")
    last = input_date("Кінець періоду: ")
    if first > last:
        first, last = last, first
    print_events([e for e in events if first <= e["date"] <= last])


def filter_by_category(events):
    category = input_text("Категорія: ").lower()
    print_events([e for e in events if e["category"].lower() == category])


def search_events(events):
    word = input_text("Слово для пошуку: ").lower()
    print_events([e for e in events
                  if word in e["title"].lower() or word in e["category"].lower()])


def show_today(events):
    today = date.today().isoformat()
    print_events([e for e in events if e["date"] == today])


def show_tomorrow(events):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    print_events([e for e in events if e["date"] == tomorrow])


def show_nearest(events):
    future = [e for e in events if get_start(e) >= datetime.now()]
    if future:
        print_events([min(future, key=get_start)])
    else:
        print("Майбутніх подій немає.")


# словник: команда -> (функція, опис)
COMMANDS = {
    "вітання": (greet, "привітатися"),
    "допомога": (show_help, "список команд"),
    "додати подію": (add_event, "створити подію"),
    "показати події": (print_events, "усі події"),
    "події на тиждень": (show_week, "події поточного тижня"),
    "події на дату": (filter_by_date, "події на конкретну дату"),
    "події за період": (filter_by_period, "події між двома датами"),
    "події за категорією": (filter_by_category, "фільтр за категорією"),
    "пошук": (search_events, "пошук за словом"),
    "редагувати подію": (edit_event, "змінити подію"),
    "видалити подію": (delete_event, "видалити подію"),
    "події на сьогодні": (show_today, "нагадування на сьогодні"),
    "події на завтра": (show_tomorrow, "нагадування на завтра"),
    "найближча подія": (show_nearest, "наступна подія"),
}


# головний цикл програми
def main():
    events = load_events()
    greet(events)
    while True:
        command = input("\n> ").strip().lower()
        if command == "вийти":
            break
        if command in COMMANDS:
            COMMANDS[command][0](events)
        else:
            print("Невідома команда. Напиши 'допомога'.")
    print("До побачення!")


if __name__ == "__main__":
    main()
