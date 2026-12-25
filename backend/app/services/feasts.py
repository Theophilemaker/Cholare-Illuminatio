"""Church days and public holidays of Rwanda. They are calculated, so nobody has to write them each year.
The two Muslim holidays follow the moon and are announced each year; a leader adds them to the calendar."""
from datetime import date, timedelta


def easter(y: int) -> date:
    """The Gregorian rule of Meeus, Jones and Butcher."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    x = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * x) // 451
    q = h + x - 7 * n + 114
    return date(y, q // 31, q % 31 + 1)


def feasts(y: int) -> list[tuple[date, str, str]]:
    """(day, name, kind). church | holiday | quiet = a day of silence or fasting, when the choir does not celebrate."""
    e, day = easter(y), timedelta(days=1)
    advent = date(y, 12, 24) - timedelta(days=(date(y, 12, 24).weekday() + 1) % 7 + 21)
    august = date(y, 8, 1)
    return sorted([
        (date(y, 1, 1), "New Year", "holiday"), (date(y, 1, 2), "Second day of the New Year", "holiday"), (date(y, 2, 1), "Heroes Day", "holiday"),
        (e - 46 * day, "Ash Wednesday", "quiet"), (e - 7 * day, "Palm Sunday", "church"), (e - 3 * day, "Holy Thursday", "church"), (e - 2 * day, "Good Friday", "quiet"), (e - day, "Easter Vigil", "church"), (e, "Easter Sunday", "church"), (e + day, "Easter Monday", "holiday"),
        (date(y, 4, 7), "Memorial of the Genocide against the Tutsi", "quiet"), (date(y, 5, 1), "Labour Day", "holiday"), (e + 49 * day, "Pentecost", "church"), (e + 63 * day, "Corpus Christi (Sunday)", "church"),
        (date(y, 7, 1), "Independence Day", "holiday"), (date(y, 7, 4), "Liberation Day", "holiday"), (august + ((4 - august.weekday()) % 7) * day, "Umuganura", "holiday"), (date(y, 8, 8), "Saint Dominic", "church"), (date(y, 8, 15), "Assumption of Mary", "church"),
        (date(y, 11, 1), "All Saints", "church"), (date(y, 11, 2), "All Souls", "church"), (date(y, 11, 22), "Saint Cecilia, patron of music", "church"), (advent, "First Sunday of Advent", "church"), (date(y, 12, 25), "Christmas", "church"), (date(y, 12, 26), "Boxing Day", "holiday")])
