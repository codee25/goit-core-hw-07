# bot.py
from collections import UserDict
from datetime import datetime, date, timedelta
import sys


# -----------------------
class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value):
        if not self.validate(value):
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)

    @staticmethod
    def validate(value):
        return isinstance(value, str) and value.isdigit() and len(value) == 10


class Birthday(Field):
    def __init__(self, value):
        # Store birthday as a string in format DD.MM.YYYY (per requirement)
        if isinstance(value, str):
            try:
                datetime.strptime(value, "%d.%m.%Y")  # validate format
                self.value = value
            except Exception:
                raise ValueError("Invalid date format. Use DD.MM.YYYY")
        else:
            raise ValueError("Birthday must be a string in format DD.MM.YYYY")

    def __str__(self):
        return self.value


class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []  # список об'єктів Phone
        self.birthday = None  # об'єкт Birthday або None

    def add_phone(self, phone_number: str):
        phone = Phone(phone_number)
        self.phones.append(phone)

    def remove_phone(self, phone_number: str):
        phone = self.find_phone(phone_number)
        if phone:
            self.phones.remove(phone)
        else:
            raise ValueError("Phone not found.")

    def edit_phone(self, old_number: str, new_number: str):
        old_phone = self.find_phone(old_number)
        if not old_phone:
            raise ValueError("Old phone number not found.")
        # Validate new phone (Phone ctor валідовує)
        new_phone = Phone(new_number)
        idx = self.phones.index(old_phone)
        self.phones[idx] = new_phone

    def find_phone(self, phone_number: str):
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, birthday_str: str):
        """
        Додає або замінює birthday (очікується формат DD.MM.YYYY)
        """
        b = Birthday(birthday_str)
        self.birthday = b

    def __str__(self):
        phones = "; ".join(p.value for p in self.phones) if self.phones else "No phones"
        bday = str(self.birthday) if self.birthday else "No birthday"
        return f"Contact name: {self.name.value}, phones: {phones}, birthday: {bday}"


class AddressBook(UserDict):
    def add_record(self, record: Record):
        self.data[record.name.value] = record

    def find(self, name: str):
        return self.data.get(name)

    def delete(self, name: str):
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError("Contact not found.")

    def __str__(self):
        if not self.data:
            return "Address book is empty."
        return "\n".join(str(rec) for rec in self.data.values())

    def get_upcoming_birthdays(self):
        today = date.today()
        end_day = today + timedelta(
            days=6
        )  # сьогодні + наступні 6 днів = 7 днів включно
        results = []

        for rec in self.data.values():
            if rec.birthday is None:
                continue
            # Birthday.value is a string 'DD.MM.YYYY' — convert to date for calculations
            try:
                bday_date = datetime.strptime(rec.birthday.value, "%d.%m.%Y").date()
            except Exception:
                # skip invalid formats
                continue

            # дата народження в поточному році
            bday_this_year = bday_date.replace(year=today.year)
            # якщо вже пройшла в цьому році — беремо наступний рік
            if bday_this_year < today:
                bday_this_year = bday_date.replace(year=today.year + 1)

            # Якщо дата потрапляє в інтервал [today, end_day]
            if today <= bday_this_year <= end_day:
                # якщо випадає на суботу(5) або неділю(6) — перенести на понеділок
                greeting_date = bday_this_year
                if greeting_date.weekday() == 5:  # Saturday
                    greeting_date += timedelta(days=2)
                elif greeting_date.weekday() == 6:  # Sunday
                    greeting_date += timedelta(days=1)

                results.append({"name": rec.name.value, "birthday": greeting_date})

        # Сортуємо за датою привітання
        results.sort(key=lambda x: x["birthday"])
        return results


# -----------------------
def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as ve:
            msg = str(ve)
            if (
                "not enough values to unpack" in msg
                or "too many values to unpack" in msg
            ):
                return "Not enough or too many arguments provided for this command."
            return f"Invalid value: {msg}"
        except IndexError:
            return "Not enough arguments provided for the command."
        except KeyError:
            return "Contact not found."
        except AttributeError:
            # e.g., when trying to access attributes on None (missing contact)
            return "Contact not found."
        except Exception as e:
            return f"An unexpected error occurred: {e}"

    return inner


# -----------------------
def parse_input(user_input: str):
    """
    Розбирає рядок користувача: перше слово — команда, решта — аргументи.
    Повертає (command, args_list)
    """
    parts = user_input.strip().split()
    if not parts:
        return "", []
    cmd = parts[0].lower()
    args = parts[1:]
    return cmd, args


# -----------------------
@input_error
def add_contact(args, book: AddressBook):
    # add [name] [phone]
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args, book: AddressBook):
    # change [name] [old_phone] [new_phone]
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args, book: AddressBook):
    # phone [name]
    name = args[0]
    record = book.find(name)
    if not record.phones:
        return "This contact has no phones."
    return ", ".join(p.value for p in record.phones)


def show_all(book: AddressBook):
    return str(book)


@input_error
def add_birthday(args, book: AddressBook):
    # add-birthday [name] [DD.MM.YYYY]
    name, bdate, *_ = args
    record = book.find(name)
    if record is None:
        # Створюємо контакт без телефону, з іменем
        record = Record(name)
        book.add_record(record)
    record.add_birthday(bdate)
    return "Birthday added."


@input_error
def show_birthday(args, book: AddressBook):
    # show-birthday [name]
    name = args[0]
    record = book.find(name)
    if record.birthday is None:
        return "Birthday not set for this contact."
    return str(record.birthday)


@input_error
def birthdays(args, book: AddressBook):
    # birthdays
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No birthdays in the upcoming 7 days."
    # Групуємо за датою привітання
    grouped = {}
    for item in upcoming:
        day = item["birthday"].strftime("%d.%m.%Y")
        grouped.setdefault(day, []).append(item["name"])

    # Форматуємо вихід
    output_lines = []
    for day in sorted(
        grouped.keys(), key=lambda d: datetime.strptime(d, "%d.%m.%Y").date()
    ):
        names = ", ".join(grouped[day])
        output_lines.append(f"{day}: {names}")

    return "\n".join(output_lines)


def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")
    print(
        "Type 'hello' for greeting, 'help' for commands list, 'close' or 'exit' to quit.\n"
    )

    while True:
        user_input = input("Enter a command: ").strip()
        if not user_input:
            print("Please enter a command.")
            continue

        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            sys.exit(0)

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command. Type 'help' to see available commands.")


if __name__ == "__main__":
    main()
