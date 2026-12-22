"""Deterministic Vedic astrology tables, Panchang, Divisional Charts, Ashtakavarga, Shadbala, KP, Jaimini, Yogini, Lal Kitab, and Transit calculations."""

from datetime import date, datetime, timedelta, timezone
import math
from zoneinfo import ZoneInfo

SIGN_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
]

PLANET_ABBR = {
    "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
    "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
}

NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]

NAKSHATRA_LORDS = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury",
] * 3

DASHA_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}
DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]

# Avakahada lookup tables indexed by Nakshatra (0..26) and Rashi (0..11)
NAKSHATRA_YONI = [
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog",
    "Cat", "Sheep", "Cat", "Rat", "Rat", "Cow",
    "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer", "Deer",
    "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse",
    "Lion", "Cow", "Elephant",
]
NAKSHATRA_GANA = [
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya",
    "Deva", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya",
    "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa",
    "Manushya", "Manushya", "Deva",
]
NAKSHATRA_NADI = [
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya",
]
NAKSHATRA_PAYA = [
    "Gold", "Silver", "Silver", "Silver", "Copper", "Copper",
    "Copper", "Iron", "Iron", "Copper", "Copper", "Copper",
    "Silver", "Silver", "Silver", "Iron", "Iron", "Gold",
    "Gold", "Copper", "Copper", "Copper", "Silver", "Silver",
    "Silver", "Iron", "Gold",
]
RASHI_VARNA = [
    "Kshatriya", "Vaishya", "Shudra", "Brahmin",
    "Kshatriya", "Vaishya", "Shudra", "Brahmin",
    "Kshatriya", "Vaishya", "Shudra", "Brahmin",
]
RASHI_VASHYA = [
    "Chatushpada (Quadruped)", "Chatushpada (Quadruped)", "Manava (Human)", "Jalachara (Water)",
    "Vanachara (Wild)", "Manava (Human)", "Manava (Human)", "Keeta (Insect)",
    "Manava (Human) / Chatushpada", "Chatushpada / Jalachara", "Manava (Human)", "Jalachara (Water)",
]

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_LORDS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]

TITHI_NAMES = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima",
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Amavasya",
]

YOGA_NAMES = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shula",
    "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyan",
    "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
]

MOVABLE_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti (Bhadra)"]

# Traditional Favourable Points by Moon Rashi (0..11)
FAVOURABLE_BY_RASHI = {
    0: {"lucky_nums": "1, 4, 7, 9", "unlucky_nums": "2, 5, 8", "days": "Tuesday, Sunday, Thursday", "planets": "Mars, Sun, Jupiter", "friends": "Leo, Sagittarius, Scorpio", "lagnas": "Aries, Leo, Sagittarius", "metal": "Copper / Gold", "gem": "Red Coral"},
    1: {"lucky_nums": "2, 6, 7", "unlucky_nums": "1, 3, 9", "days": "Friday, Wednesday, Saturday", "planets": "Venus, Mercury, Saturn", "friends": "Virgo, Capricorn, Aquarius", "lagnas": "Taurus, Virgo, Capricorn", "metal": "Silver / Platinum", "gem": "Diamond / White Sapphire"},
    2: {"lucky_nums": "3, 5, 6", "unlucky_nums": "2, 4, 9", "days": "Wednesday, Friday, Saturday", "planets": "Mercury, Venus, Saturn", "friends": "Libra, Aquarius, Taurus", "lagnas": "Gemini, Libra, Aquarius", "metal": "Bronze / Gold", "gem": "Emerald"},
    3: {"lucky_nums": "2, 7, 9", "unlucky_nums": "4, 6, 8", "days": "Monday, Tuesday, Thursday", "planets": "Moon, Mars, Jupiter", "friends": "Scorpio, Pisces, Leo", "lagnas": "Cancer, Scorpio, Pisces", "metal": "Silver", "gem": "Pearl"},
    4: {"lucky_nums": "1, 4, 5, 9", "unlucky_nums": "6, 7, 8", "days": "Sunday, Tuesday, Thursday", "planets": "Sun, Mars, Jupiter", "friends": "Aries, Sagittarius, Cancer", "lagnas": "Leo, Aries, Sagittarius", "metal": "Gold / Copper", "gem": "Ruby"},
    5: {"lucky_nums": "5, 6, 8", "unlucky_nums": "1, 2, 9", "days": "Wednesday, Friday, Saturday", "planets": "Mercury, Venus, Saturn", "friends": "Taurus, Capricorn, Gemini", "lagnas": "Virgo, Taurus, Capricorn", "metal": "Bronze / Silver", "gem": "Emerald"},
    6: {"lucky_nums": "2, 6, 7", "unlucky_nums": "1, 3, 9", "days": "Friday, Wednesday, Saturday", "planets": "Venus, Mercury, Saturn", "friends": "Gemini, Aquarius, Taurus", "lagnas": "Libra, Gemini, Aquarius", "metal": "Silver", "gem": "Diamond / Opal"},
    7: {"lucky_nums": "1, 4, 9", "unlucky_nums": "2, 5, 6", "days": "Tuesday, Sunday, Thursday", "planets": "Mars, Sun, Jupiter", "friends": "Cancer, Pisces, Aries", "lagnas": "Scorpio, Cancer, Pisces", "metal": "Copper", "gem": "Red Coral"},
    8: {"lucky_nums": "3, 5, 9", "unlucky_nums": "2, 6, 7", "days": "Thursday, Tuesday, Sunday", "planets": "Jupiter, Mars, Sun", "friends": "Aries, Leo, Pisces", "lagnas": "Sagittarius, Aries, Leo", "metal": "Gold", "gem": "Yellow Sapphire"},
    9: {"lucky_nums": "1, 2, 3, 9", "unlucky_nums": "4, 5, 8", "days": "Saturday, Wednesday, Friday", "planets": "Saturn, Mercury, Venus", "friends": "Gemini, Virgo, Aquarius", "lagnas": "Capricorn, Aries, Gemini, Leo", "metal": "Iron", "gem": "Blue Sapphire"},
    10: {"lucky_nums": "4, 6, 8", "unlucky_nums": "1, 2, 9", "days": "Saturday, Friday, Wednesday", "planets": "Saturn, Venus, Mercury", "friends": "Gemini, Libra, Capricorn", "lagnas": "Aquarius, Gemini, Libra", "metal": "Iron / Lead", "gem": "Blue Sapphire"},
    11: {"lucky_nums": "3, 7, 9", "unlucky_nums": "4, 6, 8", "days": "Thursday, Monday, Tuesday", "planets": "Jupiter, Moon, Mars", "friends": "Cancer, Scorpio, Sagittarius", "lagnas": "Pisces, Cancer, Scorpio", "metal": "Gold", "gem": "Yellow Sapphire"},
}

# Classical Ghatak Chakra by Moon Rashi (0..11)
GHATAK_BY_RASHI = {
    0: {"day": "Sunday", "karana": "Bava", "lagna": "Aries", "month": "Kartika", "nakshatra": "Magha", "prahar": "1", "rashi": "Aries", "tithi": "1, 6, 11", "yoga": "Vishkambha", "planet": "Sun"},
    1: {"day": "Saturday", "karana": "Kaulava", "lagna": "Taurus", "month": "Margashirsha", "nakshatra": "Hasta", "prahar": "2", "rashi": "Virgo", "tithi": "5, 10, 15", "yoga": "Atiganda", "planet": "Moon"},
    2: {"day": "Monday", "karana": "Taitila", "lagna": "Gemini", "month": "Ashadha", "nakshatra": "Swati", "prahar": "3", "rashi": "Aquarius", "tithi": "2, 7, 12", "yoga": "Parigha", "planet": "Mars"},
    3: {"day": "Wednesday", "karana": "Gara", "lagna": "Cancer", "month": "Pausha", "nakshatra": "Anuradha", "prahar": "4", "rashi": "Leo", "tithi": "2, 7, 12", "yoga": "Vyaghata", "planet": "Mercury"},
    4: {"day": "Saturday", "karana": "Vanija", "lagna": "Leo", "month": "Jyeshtha", "nakshatra": "Mula", "prahar": "1", "rashi": "Capricorn", "tithi": "3, 8, 13", "yoga": "Shula", "planet": "Jupiter"},
    5: {"day": "Saturday", "karana": "Vishti", "lagna": "Virgo", "month": "Bhadrapada", "nakshatra": "Shravana", "prahar": "2", "rashi": "Taurus", "tithi": "5, 10, 15", "yoga": "Dhruva", "planet": "Saturn"},
    6: {"day": "Thursday", "karana": "Balava", "lagna": "Libra", "month": "Shravana", "nakshatra": "Shatabhisha", "prahar": "3", "rashi": "Sagittarius", "tithi": "4, 9, 14", "yoga": "Vyatipata", "planet": "Venus"},
    7: {"day": "Friday", "karana": "Bava", "lagna": "Scorpio", "month": "Ashwin", "nakshatra": "Revati", "prahar": "4", "rashi": "Taurus", "tithi": "1, 6, 11", "yoga": "Vaidhriti", "planet": "Rahu"},
    8: {"day": "Friday", "karana": "Kaulava", "lagna": "Sagittarius", "month": "Chaitra", "nakshatra": "Ashwini", "prahar": "1", "rashi": "Pisces", "tithi": "3, 8, 13", "yoga": "Vajra", "planet": "Saturn"},
    9: {"day": "Tuesday", "karana": "Shakuni", "lagna": "Aquarius", "month": "Vaishakha", "nakshatra": "Rohini", "prahar": "4", "rashi": "Leo", "tithi": "4, 9, 14", "yoga": "Ganda", "planet": "Moon, Mars, Sun"},
    10: {"day": "Thursday", "karana": "Taitila", "lagna": "Capricorn", "month": "Magha", "nakshatra": "Ardra", "prahar": "2", "rashi": "Sagittarius", "tithi": "3, 8, 13", "yoga": "Parigha", "planet": "Mars"},
    11: {"day": "Friday", "karana": "Gara", "lagna": "Pisces", "month": "Phalguna", "nakshatra": "Ashlesha", "prahar": "3", "rashi": "Aquarius", "tithi": "5, 10, 15", "yoga": "Atiganda", "planet": "Mercury"},
}

# Parashari Natural Friendship (Naisargika Maitri) among 7 planets
_NATURAL_FRIEND_MAP = {
    "Sun": {"friends": {"Moon", "Mars", "Jupiter"}, "neutral": {"Mercury"}, "enemies": {"Venus", "Saturn"}},
    "Moon": {"friends": {"Sun", "Mercury"}, "neutral": {"Mars", "Jupiter", "Venus", "Saturn"}, "enemies": set()},
    "Mars": {"friends": {"Sun", "Moon", "Jupiter"}, "neutral": {"Venus", "Saturn"}, "enemies": {"Mercury"}},
    "Mercury": {"friends": {"Sun", "Venus"}, "neutral": {"Mars", "Jupiter", "Saturn"}, "enemies": {"Moon"}},
    "Jupiter": {"friends": {"Sun", "Moon", "Mars"}, "neutral": {"Saturn"}, "enemies": {"Mercury", "Venus"}},
    "Venus": {"friends": {"Mercury", "Saturn"}, "neutral": {"Mars", "Jupiter"}, "enemies": {"Sun", "Moon"}},
    "Saturn": {"friends": {"Mercury", "Venus"}, "neutral": {"Jupiter"}, "enemies": {"Sun", "Moon", "Mars"}},
}

EXALTATION_SIGNS = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
EXALTATION_DEG = {"Sun": 10.0, "Moon": 33.0, "Mars": 298.0, "Mercury": 165.0, "Jupiter": 95.0, "Venus": 357.0, "Saturn": 200.0}
DEBILITATION_SIGNS = {"Sun": 6, "Moon": 7, "Mars": 3, "Mercury": 11, "Jupiter": 9, "Venus": 5, "Saturn": 0}
DEBILITATION_DEG = {"Sun": 190.0, "Moon": 213.0, "Mars": 118.0, "Mercury": 345.0, "Jupiter": 275.0, "Venus": 177.0, "Saturn": 20.0}
OWN_SIGNS = {
    "Sun": {4}, "Moon": {3}, "Mars": {0, 7}, "Mercury": {2, 5},
    "Jupiter": {8, 11}, "Venus": {1, 6}, "Saturn": {9, 10}, "Rahu": {10}, "Ketu": {7},
}

# Classical Parashari Bhinnashtakavarga favourable house offsets (1-based from contributor)
_ASHTAKAVARGA_RULES: dict[str, dict[str, list[int]]] = {
    "Sun": {
        "Sun": [1, 2, 4, 7, 8, 9, 10, 11],
        "Moon": [3, 6, 10, 11],
        "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [3, 5, 6, 9, 10, 11, 12],
        "Jupiter": [5, 6, 9, 11],
        "Venus": [6, 7, 12],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Ascendant": [3, 4, 6, 10, 11, 12],
    },
    "Moon": {
        "Sun": [3, 6, 7, 8, 10, 11],
        "Moon": [1, 3, 6, 7, 10, 11],
        "Mars": [2, 3, 5, 6, 9, 10, 11],
        "Mercury": [1, 3, 4, 5, 7, 8, 10, 11],
        "Jupiter": [1, 4, 7, 8, 10, 11, 12],
        "Venus": [3, 4, 5, 7, 9, 10, 11],
        "Saturn": [3, 5, 6, 11],
        "Ascendant": [3, 6, 10, 11],
    },
    "Mars": {
        "Sun": [3, 5, 6, 10, 11],
        "Moon": [3, 6, 11],
        "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [3, 5, 6, 11],
        "Jupiter": [6, 10, 11, 12],
        "Venus": [6, 8, 11, 12],
        "Saturn": [1, 4, 7, 8, 9, 10, 11],
        "Ascendant": [1, 3, 6, 10, 11],
    },
    "Mercury": {
        "Sun": [5, 6, 9, 11, 12],
        "Moon": [2, 4, 6, 8, 10, 11],
        "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [1, 3, 5, 6, 9, 10, 11, 12],
        "Jupiter": [6, 8, 11, 12],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 11],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Ascendant": [1, 2, 4, 6, 8, 10, 11],
    },
    "Jupiter": {
        "Sun": [1, 2, 3, 4, 7, 8, 9, 10, 11],
        "Moon": [2, 5, 7, 9, 11],
        "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [1, 2, 4, 5, 6, 9, 10, 11],
        "Jupiter": [1, 2, 3, 4, 7, 8, 10, 11],
        "Venus": [2, 5, 6, 9, 10, 11],
        "Saturn": [3, 5, 6, 12],
        "Ascendant": [1, 2, 4, 5, 6, 7, 9, 10, 11],
    },
    "Venus": {
        "Sun": [8, 11, 12],
        "Moon": [1, 2, 3, 4, 5, 8, 9, 11, 12],
        "Mars": [3, 5, 6, 9, 11, 12],
        "Mercury": [3, 5, 6, 9, 11],
        "Jupiter": [5, 8, 9, 10, 11],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 10, 11],
        "Saturn": [3, 4, 5, 8, 9, 10, 11],
        "Ascendant": [1, 2, 3, 4, 5, 8, 9, 11],
    },
    "Saturn": {
        "Sun": [1, 2, 4, 7, 8, 10, 11],
        "Moon": [3, 6, 11],
        "Mars": [3, 5, 6, 10, 11, 12],
        "Mercury": [6, 8, 9, 10, 11, 12],
        "Jupiter": [5, 6, 11, 12],
        "Venus": [6, 11, 12],
        "Saturn": [3, 5, 6, 11],
        "Ascendant": [1, 3, 4, 6, 10, 11],
    },
}

SHODASHVARGA_DEFS = [
    ("D1", "Lagna (D1)", "Body & General"),
    ("D2", "Hora (D2)", "Wealth & Prosperity"),
    ("D3", "Drekkana (D3)", "Siblings & Courage"),
    ("D4", "Chaturthamsa (D4)", "Fortune & Assets"),
    ("D7", "Saptamsa (D7)", "Children & Progeny"),
    ("D9", "Navamsa (D9)", "Spouse & Dharma"),
    ("D10", "Dashamsa (D10)", "Career & Profession"),
    ("D12", "Dwadasamsa (D12)", "Parents & Lineage"),
    ("D16", "Shodasamsa (D16)", "Vehicles & Comforts"),
    ("D20", "Vimsamsa (D20)", "Spiritual Pursuits"),
    ("D24", "Chaturvimsamsa (D24)", "Education & Learning"),
    ("D27", "Saptavimsamsa (D27)", "Strength & Vitality"),
    ("D30", "Trimsamsa (D30)", "Misfortunes & Challenges"),
    ("D40", "Khavedamsa (D40)", "Auspicious Results"),
    ("D45", "Akshavedamsa (D45)", "General Conduct"),
    ("D60", "Shashtiamsa (D60)", "Past Karma & Overall"),
]

YOGINI_SEQUENCE = [
    ("Mangala", 1), ("Pingala", 2), ("Dhanya", 3), ("Bhramari", 4),
    ("Bhadrika", 5), ("Ulka", 6), ("Siddha", 7), ("Sankata", 8),
]


def format_dms_colon(deg: float) -> str:
    d = int(deg)
    rem = (deg - d) * 60.0
    m = int(rem)
    s = int(round((rem - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}:{m:02d}:{s:02d}"


def get_varga_sign_num(sidereal_lon: float, division: int) -> int:
    """Compute Parashari divisional chart sign number (1..12) for any of the 16 Vargas."""
    lon = sidereal_lon % 360.0
    sign_idx = int(lon // 30.0)  # 0..11
    deg_in_sign = lon - (sign_idx * 30.0)
    is_odd = (sign_idx % 2 == 0)  # Aries=0 is odd sign (1)

    if division == 1:
        return sign_idx + 1
    if division == 2:  # Hora: odd 0-15 Sun(5), 15-30 Moon(4); even 0-15 Moon(4), 15-30 Sun(5)
        first_half = deg_in_sign < 15.0
        if is_odd:
            return 5 if first_half else 4
        return 4 if first_half else 5
    if division == 3:  # Drekkana: 1st, 5th, 9th
        part = min(2, int(deg_in_sign // 10.0))
        return ((sign_idx + part * 4) % 12) + 1
    if division == 4:  # Chaturthamsa: 1st, 4th, 7th, 10th
        part = min(3, int(deg_in_sign // 7.5))
        return ((sign_idx + part * 3) % 12) + 1
    if division == 7:  # Saptamsa
        part = min(6, int(deg_in_sign // (30.0 / 7.0)))
        start = sign_idx if is_odd else (sign_idx + 6) % 12
        return ((start + part) % 12) + 1
    if division == 9:  # Navamsa
        part = min(8, int(deg_in_sign // (30.0 / 9.0)))
        start = {0: 0, 1: 9, 2: 6, 3: 3}[sign_idx % 4]
        return ((start + part) % 12) + 1
    if division == 10:  # Dashamsa
        part = min(9, int(deg_in_sign // 3.0))
        start = sign_idx if is_odd else (sign_idx + 8) % 12
        return ((start + part) % 12) + 1
    if division == 12:  # Dwadasamsa
        part = min(11, int(deg_in_sign // 2.5))
        return ((sign_idx + part) % 12) + 1
    if division == 16:  # Shodasamsa
        part = min(15, int(deg_in_sign // (30.0 / 16.0)))
        start = {0: 0, 1: 4, 2: 8}[sign_idx % 3]
        return ((start + part) % 12) + 1
    if division == 20:  # Vimsamsa
        part = min(19, int(deg_in_sign // 1.5))
        start = {0: 0, 1: 8, 2: 4}[sign_idx % 3]
        return ((start + part) % 12) + 1
    if division == 24:  # Chaturvimsamsa
        part = min(23, int(deg_in_sign // 1.25))
        start = 4 if is_odd else 3
        return ((start + part) % 12) + 1
    if division == 27:  # Saptavimsamsa
        part = min(26, int(deg_in_sign // (30.0 / 27.0)))
        start = {0: 0, 1: 3, 2: 6, 3: 9}[sign_idx % 4]
        return ((start + part) % 12) + 1
    if division == 30:  # Trimsamsa (Parashari unequal degrees)
        if is_odd:
            if deg_in_sign < 5: return 1
            if deg_in_sign < 10: return 11
            if deg_in_sign < 18: return 9
            if deg_in_sign < 25: return 3
            return 7
        else:
            if deg_in_sign < 5: return 2
            if deg_in_sign < 12: return 6
            if deg_in_sign < 20: return 12
            if deg_in_sign < 25: return 10
            return 8
    if division == 40:  # Khavedamsa
        part = min(39, int(deg_in_sign // 0.75))
        start = 0 if is_odd else 6
        return ((start + part) % 12) + 1
    if division == 45:  # Akshavedamsa
        part = min(44, int(deg_in_sign // (30.0 / 45.0)))
        start = {0: 0, 1: 4, 2: 8}[sign_idx % 3]
        return ((start + part) % 12) + 1
    if division == 60:  # Shashtiamsa
        part = min(59, int(deg_in_sign // 0.5))
        return ((sign_idx + part) % 12) + 1
    return sign_idx + 1


def compute_sunrise_sunset(local_dt: datetime, lat: float, lon: float, ts, eph) -> tuple[str, str, str, float]:
    """Compute approximate local sunrise, sunset, day duration, and ishtakala (ghati-pal-vipal)."""
    from skyfield.api import wgs84
    from skyfield import almanac

    tz = local_dt.tzinfo or timezone.utc
    day_start = datetime(local_dt.year, local_dt.month, local_dt.day, 0, 0, 0, tzinfo=tz)
    day_end = day_start + timedelta(days=1)

    t0 = ts.from_datetime(day_start.astimezone(timezone.utc))
    t1 = ts.from_datetime(day_end.astimezone(timezone.utc))
    observer = eph["earth"] + wgs84.latlon(lat, lon)

    rise_times, rise_flags = almanac.find_risings(observer, eph["sun"], t0, t1)
    set_times, set_flags = almanac.find_settings(observer, eph["sun"], t0, t1)

    sunrise_dt = None
    sunset_dt = None
    for rt, rf in zip(rise_times, rise_flags):
        if rf:
            sunrise_dt = rt.utc_datetime().replace(tzinfo=timezone.utc).astimezone(tz)
            break
    for st, sf in zip(set_times, set_flags):
        if sf:
            sunset_dt = st.utc_datetime().replace(tzinfo=timezone.utc).astimezone(tz)
            break

    if not sunrise_dt or not sunset_dt:
        return "06:00:00", "18:00:00", "12:00:00", 0.0

    dur_sec = max(0, int((sunset_dt - sunrise_dt).total_seconds()))
    dh, drem = divmod(dur_sec, 3600)
    dm, ds = divmod(drem, 60)
    dur_str = f"{dh:02d}:{dm:02d}:{ds:02d}"

    # Ishtakala in Ghatis since sunrise (1 day = 24h = 60 ghatis => 1h = 2.5 ghatis)
    diff_hours = ((local_dt - sunrise_dt).total_seconds() % 86400.0) / 3600.0
    isht_ghati = diff_hours * 2.5
    return sunrise_dt.strftime("%H:%M:%S"), sunset_dt.strftime("%H:%M:%S"), dur_str, isht_ghati


def format_ghati_pal(ghatis: float) -> str:
    g = int(ghatis)
    rem_p = (ghatis - g) * 60.0
    p = int(rem_p)
    vp = int(round((rem_p - p) * 60.0))
    if vp == 60:
        vp = 0
        p += 1
    if p == 60:
        p = 0
        g += 1
    return f"{g:03d}-{p:02d}-{vp:02d}"


def compute_panchang(sun_sid: float, moon_sid: float, birth_dt: datetime) -> dict:
    """Compute Tithi, Paksha, Yoga, Karana, and Hindu Weekday."""
    diff = (moon_sid - sun_sid) % 360.0
    tithi_idx = int(diff // 12.0) % 30
    paksha = "Shukla" if tithi_idx < 15 else "Krishna"
    tithi_name = TITHI_NAMES[tithi_idx]

    yoga_idx = int(((sun_sid + moon_sid) % 360.0) // (360.0 / 27.0)) % 27
    yoga_name = YOGA_NAMES[yoga_idx]

    karana_idx = int(diff // 6.0) % 60
    if karana_idx == 0:
        karana_name = "Kimstughna"
    elif karana_idx >= 57:
        karana_name = {57: "Shakuni", 58: "Chatushpada", 59: "Naga"}[karana_idx]
    else:
        karana_name = MOVABLE_KARANAS[(karana_idx - 1) % 7]

    weekday = WEEKDAYS[birth_dt.weekday()]
    return {
        "tithi": tithi_name,
        "tithi_num": (tithi_idx % 15) + 1,
        "paksha": paksha,
        "yoga": yoga_name,
        "karana": karana_name,
        "weekday": weekday,
        "day_lord": WEEKDAY_LORDS[birth_dt.weekday()],
    }


def compute_ashtakavarga(planet_sign_nums: dict[str, int], asc_sign_num: int) -> dict:
    """Compute Prastarashtakavarga (8x12 binary tables) and Bhinnashtakavarga / Sarvashtakavarga."""
    contributors = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"]
    pos_map = {**planet_sign_nums, "Ascendant": asc_sign_num}
    prastara: dict[str, dict[str, list[int]]] = {}
    bhinna: dict[str, list[int]] = {}

    for target_planet, rules in _ASHTAKAVARGA_RULES.items():
        matrix: dict[str, list[int]] = {}
        totals = [0] * 12
        for contrib in contributors:
            row = [0] * 12
            c_sign = pos_map[contrib]  # 1..12
            for offset in rules[contrib]:
                sign_idx = ((c_sign - 1) + (offset - 1)) % 12
                row[sign_idx] = 1
                totals[sign_idx] += 1
            matrix[contrib] = row
        prastara[target_planet] = matrix
        bhinna[target_planet] = totals

    sarva = [sum(bhinna[p][i] for p in bhinna) for i in range(12)]
    return {"prastara": prastara, "bhinna": bhinna, "sarva": sarva}


def compute_maitri(planet_sign_nums: dict[str, int]) -> dict:
    """Compute Natural, Temporary, and Panchadha (5-fold) friendship matrices for 7 planets."""
    seven = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    natural: dict[str, dict[str, str]] = {p: {} for p in seven}
    temporary: dict[str, dict[str, str]] = {p: {} for p in seven}
    panchadha: dict[str, dict[str, str]] = {p: {} for p in seven}

    for p1 in seven:
        for p2 in seven:
            if p1 == p2:
                natural[p1][p2] = "..."
                temporary[p1][p2] = "..."
                panchadha[p1][p2] = "..."
                continue

            if p2 in _NATURAL_FRIEND_MAP[p1]["friends"]:
                nat = "Friend"
                nat_score = 1
            elif p2 in _NATURAL_FRIEND_MAP[p1]["enemies"]:
                nat = "Enemy"
                nat_score = -1
            else:
                nat = "Neutral"
                nat_score = 0

            rel_house = ((planet_sign_nums[p2] - planet_sign_nums[p1]) % 12) + 1
            if rel_house in (2, 3, 4, 10, 11, 12):
                tmp = "Friend"
                tmp_score = 1
            else:
                tmp = "Enemy"
                tmp_score = -1

            tot = nat_score + tmp_score
            comp = {2: "Great Friend", 1: "Friend", 0: "Neutral", -1: "Enemy", -2: "Great Enemy"}[tot]
            natural[p1][p2] = nat
            temporary[p1][p2] = tmp
            panchadha[p1][p2] = comp

    return {"natural": natural, "temporary": temporary, "panchadha": panchadha}


def get_kp_lords(lon: float) -> tuple[str, str, str, str]:
    """Return (Sign Lord, Star Lord, Sub Lord, Sub-Sub Lord) for a sidereal longitude."""
    l_deg = lon % 360.0
    sign_idx = int(l_deg // 30.0)
    sign_lord = SIGN_LORDS[sign_idx]

    nak_span = 360.0 / 27.0
    nak_idx = int(l_deg // nak_span) % 27
    star_lord = NAKSHATRA_LORDS[nak_idx]

    offset_in_nak = l_deg - (nak_idx * nak_span)
    start_idx = DASHA_ORDER.index(star_lord)

    sub_lord = star_lord
    sub_start = 0.0
    sub_span = nak_span
    cursor = 0.0
    for off in range(9):
        lord = DASHA_ORDER[(start_idx + off) % 9]
        span = nak_span * (DASHA_YEARS[lord] / 120.0)
        if offset_in_nak < cursor + span or off == 8:
            sub_lord = lord
            sub_start = cursor
            sub_span = span
            break
        cursor += span

    offset_in_sub = offset_in_nak - sub_start
    sub_start_idx = DASHA_ORDER.index(sub_lord)
    sub_sub_lord = sub_lord
    cursor2 = 0.0
    for off in range(9):
        lord = DASHA_ORDER[(sub_start_idx + off) % 9]
        span2 = sub_span * (DASHA_YEARS[lord] / 120.0)
        if offset_in_sub < cursor2 + span2 or off == 8:
            sub_sub_lord = lord
            break
        cursor2 += span2

    return sign_lord, star_lord, sub_lord, sub_sub_lord


def compute_shadbala_and_bhavabala(
    planet_lons: dict[str, float],
    planet_retro: dict[str, bool],
    planet_sign_nums: dict[str, int],
    asc_lon: float,
    mc_lon: float,
    bhinna: dict[str, list[int]],
    maitri: dict,
    birth_dt: datetime,
    is_day_birth: bool,
) -> dict:
    """Compute classical Shadbala (6-fold strength in Virupas/Rupas) and Bhavabala."""
    seven = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    naisar = {"Sun": 60.0, "Moon": 51.43, "Mars": 17.14, "Mercury": 25.71, "Jupiter": 34.29, "Venus": 42.86, "Saturn": 8.57}
    min_req = {"Sun": 5.0, "Moon": 6.0, "Mars": 5.0, "Mercury": 7.0, "Jupiter": 6.5, "Venus": 5.5, "Saturn": 5.0}

    # Dignified points for Saptavargaja Bala
    varga_divs = [1, 2, 3, 7, 9, 12, 30]
    sun_lon = planet_lons["Sun"]
    moon_lon = planet_lons["Moon"]
    paksha_deg = abs(((moon_lon - sun_lon) % 360.0))
    if paksha_deg > 180.0:
        paksha_deg = 360.0 - paksha_deg
    paksha_virupa = (paksha_deg / 180.0) * 60.0

    rows_by_metric: dict[str, dict[str, float]] = {
        m: {} for m in [
            "Uchcha Bala", "Saptavargaja Bala", "Ojhayugmarasyamsa Bala", "Kendra Bala", "Drekkana Bala",
            "Total Sthana Bala", "Total Digbala", "Natonnata Bala", "Paksha Bala", "Tribhaga Bala",
            "Abda Bala", "Masa Bala", "Vara Bala", "Hora Bala", "Ayana Bala", "Yuddha Bala",
            "Total Kala Bala", "Total Cheshta Bala", "Total Naisargika Bala", "Total Drik Bala",
            "Total Shadbala", "Shadbala (Rupas)", "Minimum Required", "Ratio", "Relative Rank",
        ]
    }

    wd = birth_dt.weekday()
    vara_lord = WEEKDAY_LORDS[wd]
    day_lord = vara_lord

    for p in seven:
        lon = planet_lons[p]
        deb = DEBILITATION_DEG[p]
        diff_deb = abs(((lon - deb + 180.0) % 360.0) - 180.0)
        uchcha = round((diff_deb / 180.0) * 60.0, 2)

        # Saptavargaja Bala across 7 vargas
        sapta = 0.0
        for div in varga_divs:
            v_sign = get_varga_sign_num(lon, div) - 1
            if v_sign in OWN_SIGNS[p]:
                sapta += 30.0
            else:
                lord = SIGN_LORDS[v_sign]
                rel = maitri["panchadha"][p].get(lord, "Neutral")
                sapta += {"Great Friend": 22.5, "Friend": 15.0, "Neutral": 10.0, "Enemy": 5.0, "Great Enemy": 2.5}.get(rel, 10.0)
        sapta = round(sapta, 2)

        # Ojhayugma (Rashi + Navamsa odd/even)
        r_odd = ((planet_sign_nums[p] - 1) % 2 == 0)
        n_odd = ((get_varga_sign_num(lon, 9) - 1) % 2 == 0)
        prefers_even = p in ("Moon", "Venus")
        ojha = (15.0 if (r_odd != prefers_even) else 0.0) + (15.0 if (n_odd != prefers_even) else 0.0)

        # Kendra Bala from Lagna sign
        rel_h = ((planet_sign_nums[p] - (int(asc_lon // 30.0) + 1)) % 12) + 1
        kendra = 60.0 if rel_h in (1, 4, 7, 10) else (30.0 if rel_h in (2, 5, 8, 11) else 15.0)

        # Drekkana Bala
        drek_part = int((lon % 30.0) // 10.0)
        drek = 15.0 if ((p in ("Sun", "Mars", "Jupiter") and drek_part == 0) or (p in ("Mercury", "Saturn") and drek_part == 1) or (p in ("Moon", "Venus") and drek_part == 2)) else 1.0

        sthana = round(uchcha + sapta + ojha + kendra + drek, 2)

        # Digbala (directional strength: Sun/Mars MC(10th), Moon/Venus IC(4th), Mercury/Jupiter Asc(1st), Saturn Desc(7th))
        best_pt = {"Sun": mc_lon, "Mars": mc_lon, "Moon": (mc_lon + 180) % 360, "Venus": (mc_lon + 180) % 360, "Mercury": asc_lon, "Jupiter": asc_lon, "Saturn": (asc_lon + 180) % 360}[p]
        dig_weak = (best_pt + 180.0) % 360.0
        dig_arc = abs(((lon - dig_weak + 180.0) % 360.0) - 180.0)
        dig = round((dig_arc / 180.0) * 60.0, 2)

        # Kala Bala components
        hour_frac = birth_dt.hour + birth_dt.minute / 60.0
        dist_noon = abs(12.0 - hour_frac)
        diurnal_strength = max(0.0, (1.0 - dist_noon / 12.0) * 60.0)
        if p == "Mercury":
            nato = 60.0
        elif p in ("Sun", "Jupiter", "Venus"):
            nato = round(diurnal_strength, 2)
        else:
            nato = round(60.0 - diurnal_strength, 2)

        paksha = round((60.0 - paksha_virupa) if p in ("Sun", "Mars", "Saturn") else (paksha_virupa * 2 if p == "Moon" else paksha_virupa), 2)
        if p == "Moon":
            paksha = round(paksha_virupa, 2)
        tribhaga = 60.0 if (p == "Jupiter" or (is_day_birth and p in ("Sun", "Mercury")) or (not is_day_birth and p in ("Moon", "Venus", "Mars"))) else 0.0
        abda = 15.0 if p == "Jupiter" else 0.0
        masa = 30.0 if p == "Mars" else 0.0
        vara = 45.0 if p == day_lord else 0.0
        hora = 60.0 if p == day_lord else 0.0
        # Ayana Bala from declination proxy using sine of tropical-ish longitude
        decl_factor = abs(math.sin(math.radians((lon + 23.8) % 360.0))) * 30.0
        ayana = round(30.0 + decl_factor if p in ("Sun", "Mars", "Jupiter", "Venus") else (30.0 - decl_factor if p in ("Moon", "Saturn") else 30.0), 2)
        yuddha = 0.0
        kala = round(nato + paksha + tribhaga + abda + masa + vara + hora + ayana + yuddha, 2)

        # Cheshta Bala (retrograde = high strength, Sun/Moon from Ayana/Paksha)
        if p == "Sun":
            cheshta = ayana
        elif p == "Moon":
            cheshta = paksha
        elif planet_retro.get(p):
            cheshta = 52.0
        else:
            cheshta = round(15.0 + 25.0 * abs(math.sin(math.radians(lon - sun_lon))), 2)

        nais = naisar[p]
        drik = round(sum(bhinna[p]) / 4.0 - 5.0, 2)

        total_shad = round(sthana + dig + kala + cheshta + nais + drik, 2)
        rupas = round(total_shad / 60.0, 2)
        ratio = round(rupas / min_req[p], 2)

        rows_by_metric["Uchcha Bala"][p] = uchcha
        rows_by_metric["Saptavargaja Bala"][p] = sapta
        rows_by_metric["Ojhayugmarasyamsa Bala"][p] = ojha
        rows_by_metric["Kendra Bala"][p] = kendra
        rows_by_metric["Drekkana Bala"][p] = drek
        rows_by_metric["Total Sthana Bala"][p] = sthana
        rows_by_metric["Total Digbala"][p] = dig
        rows_by_metric["Natonnata Bala"][p] = nato
        rows_by_metric["Paksha Bala"][p] = paksha
        rows_by_metric["Tribhaga Bala"][p] = tribhaga
        rows_by_metric["Abda Bala"][p] = abda
        rows_by_metric["Masa Bala"][p] = masa
        rows_by_metric["Vara Bala"][p] = vara
        rows_by_metric["Hora Bala"][p] = hora
        rows_by_metric["Ayana Bala"][p] = ayana
        rows_by_metric["Yuddha Bala"][p] = yuddha
        rows_by_metric["Total Kala Bala"][p] = kala
        rows_by_metric["Total Cheshta Bala"][p] = cheshta
        rows_by_metric["Total Naisargika Bala"][p] = nais
        rows_by_metric["Total Drik Bala"][p] = drik
        rows_by_metric["Total Shadbala"][p] = total_shad
        rows_by_metric["Shadbala (Rupas)"][p] = rupas
        rows_by_metric["Minimum Required"][p] = min_req[p]
        rows_by_metric["Ratio"][p] = ratio

    ranked = sorted(seven, key=lambda x: rows_by_metric["Ratio"][x], reverse=True)
    for idx, p in enumerate(ranked, 1):
        rows_by_metric["Relative Rank"][p] = idx

    # Bhavabala (12 houses)
    asc_sign = int(asc_lon // 30.0) + 1
    bhava_rows: dict[str, list[float]] = {
        "Bhavadhipati Bala": [], "Bhava Digbala": [], "Bhava Drishti Bala": [],
        "Total Bhava Bala": [], "Total Bhava Bala (Rupas)": [], "Relative Rank": [0.0] * 12,
    }
    for h in range(1, 13):
        h_sign_idx = ((asc_sign - 1) + (h - 1)) % 12
        lord = SIGN_LORDS[h_sign_idx]
        adhipati = rows_by_metric["Total Shadbala"][lord]
        digb = 60.0 if h in (1, 10) else (40.0 if h in (3, 5, 11) else (30.0 if h in (4, 7) else 20.0))
        drishti = round((bhinna["Jupiter"][h_sign_idx] * 6.0) - 10.0, 2)
        tot_b = round(adhipati + digb + drishti, 2)
        bhava_rows["Bhavadhipati Bala"].append(adhipati)
        bhava_rows["Bhava Digbala"].append(digb)
        bhava_rows["Bhava Drishti Bala"].append(drishti)
        bhava_rows["Total Bhava Bala"].append(tot_b)
        bhava_rows["Total Bhava Bala (Rupas)"].append(round(tot_b / 60.0, 2))

    h_ranked = sorted(range(12), key=lambda idx: bhava_rows["Total Bhava Bala"][idx], reverse=True)
    for rank, h_idx in enumerate(h_ranked, 1):
        bhava_rows["Relative Rank"][h_idx] = rank

    return {"shadbala": rows_by_metric, "bhavabala": bhava_rows}


_WESTERN_ASPECTS = [
    ("Conj", 0.0, 15.0, 10),
    ("Oppos", 180.0, 15.0, 10),
    ("Trine", 120.0, 6.0, 3),
    ("Square", 90.0, 6.0, 3),
    ("Sext", 60.0, 6.0, 3),
    ("SemiSq", 45.0, 1.0, 1),
    ("Novile", 40.0, 1.0, 1),
    ("Quint", 72.0, 1.0, 1),
    ("Sesqui", 135.0, 1.0, 1),
    ("Quinc", 150.0, 1.0, 1),
]


def compute_western_aspect(lon_a: float, lon_b: float) -> str:
    diff = abs(((lon_a - lon_b + 180.0) % 360.0) - 180.0)
    for name, exact, orb, _ in _WESTERN_ASPECTS:
        delta = abs(diff - exact)
        if delta <= orb:
            return f"{name} ({delta:.2f}°)"
    return "—"


def compute_sade_sati_periods(moon_sign_num: int, birth_date: date, ayanamsha_deg: float, ts, eph) -> list[dict]:
    """Scan Saturn's sidereal sign transits across ~105 years from birth for Sade Sati & Dhaiya (Panoti)."""
    earth = eph["earth"]
    saturn = eph["saturn barycenter"]
    sade_signs = {
        ((moon_sign_num - 2) % 12) + 1: ("Sade Sati", "Rising"),
        moon_sign_num: ("Sade Sati", "Peak"),
        (moon_sign_num % 12) + 1: ("Sade Sati", "Setting"),
        ((moon_sign_num + 2) % 12) + 1: ("Small Panoti", ""),
        ((moon_sign_num + 6) % 12) + 1: ("Small Panoti", ""),
    }

    start_year = max(1900, birth_date.year)
    end_year = min(2050, birth_date.year + 100)
    # Sample every 15 days across JPL DE421 range (1900-2050)
    cur = datetime(start_year, birth_date.month, min(28, birth_date.day), 12, 0, tzinfo=timezone.utc)
    limit = datetime(end_year, 12, 1, 12, 0, tzinfo=timezone.utc)

    periods: list[dict] = []
    active_sign: int | None = None
    active_start: datetime | None = None

    while cur <= limit:
        t = ts.from_datetime(cur)
        _, lon, _ = earth.at(t).observe(saturn).apparent().ecliptic_latlon("date")
        sid_lon = (float(lon.degrees) - ayanamsha_deg) % 360.0
        s_num = int(sid_lon // 30.0) + 1
        if s_num in sade_signs:
            if active_sign is None:
                active_sign = s_num
                active_start = cur
            elif s_num != active_sign:
                kind, phase = sade_signs[active_sign]
                periods.append({
                    "kind": kind,
                    "sign": SIGN_NAMES[active_sign - 1],
                    "start": active_start.strftime("%b %d, %Y") if active_start else "",
                    "end": cur.strftime("%b %d, %Y"),
                    "phase": phase,
                })
                active_sign = s_num
                active_start = cur
        else:
            if active_sign is not None:
                kind, phase = sade_signs[active_sign]
                periods.append({
                    "kind": kind,
                    "sign": SIGN_NAMES[active_sign - 1],
                    "start": active_start.strftime("%b %d, %Y") if active_start else "",
                    "end": cur.strftime("%b %d, %Y"),
                    "phase": phase,
                })
                active_sign = None
                active_start = None
        cur += timedelta(days=15)

    if active_sign is not None and active_start is not None:
        kind, phase = sade_signs[active_sign]
        periods.append({
            "kind": kind,
            "sign": SIGN_NAMES[active_sign - 1],
            "start": active_start.strftime("%b %d, %Y"),
            "end": limit.strftime("%b %d, %Y"),
            "phase": phase,
        })
    return periods


def compute_yogini_dasha(moon_nak_idx: int, frac_elapsed: float, birth_local_dt: datetime, year_days: float) -> list[dict]:
    """Compute 24 Yogini Mahadasha blocks (3 x 36-year cycles) with 8 Antardashas each."""
    # Classical Yogini start index: (nakshatra_1_to_27 + 3) % 8 (1=Mangala..0=Sankata)
    start_idx = ((moon_nak_idx + 1 + 3 - 1) % 8)
    blocks: list[dict] = []
    cursor = birth_local_dt

    for cycle in range(3):
        for step in range(8):
            idx = (start_idx + step) % 8
            lord, full_yrs = YOGINI_SEQUENCE[idx]
            dur_yrs = full_yrs * (1.0 - frac_elapsed) if (cycle == 0 and step == 0) else float(full_yrs)
            end_dt = cursor + timedelta(days=dur_yrs * year_days)

            antars = []
            a_cursor = cursor
            for a_step in range(8):
                a_idx = (idx + a_step) % 8
                a_lord, a_yrs = YOGINI_SEQUENCE[a_idx]
                a_dur = dur_yrs * (a_yrs / 36.0)
                a_end = a_cursor + timedelta(days=a_dur * year_days)
                antars.append((a_lord[:3], a_end.strftime("%d-%m-%y")))
                a_cursor = a_end

            blocks.append({
                "lord": lord,
                "years": full_yrs,
                "start": cursor.strftime("%d-%m-%y"),
                "end": end_dt.strftime("%d-%m-%y"),
                "antars": antars,
            })
            cursor = end_dt
    return blocks


def compute_chara_dasha(asc_sign_num: int, planet_sign_nums: dict[str, int], birth_local_dt: datetime) -> list[dict]:
    """Compute Jaimini Chara Mahadasha (12 signs) and Antardashas."""
    # Savya (forward) vs Apasavya (reverse) based on 9th sign polarity
    ninth_sign = ((asc_sign_num - 1 + 8) % 12) + 1
    direct = ninth_sign in (1, 2, 3, 7, 8, 9)
    step = 1 if direct else -1

    dashas = []
    cursor = birth_local_dt
    for i in range(12):
        s_num = ((asc_sign_num - 1 + i * step) % 12) + 1
        lord = SIGN_LORDS[s_num - 1]
        lord_sign = planet_sign_nums[lord]
        if lord_sign == s_num:
            yrs = 12
        else:
            if s_num in (1, 2, 3, 7, 8, 9):
                dist = (lord_sign - s_num) % 12
            else:
                dist = (s_num - lord_sign) % 12
            yrs = max(1, dist)
        end_dt = datetime(cursor.year + yrs, cursor.month, min(28, cursor.day), tzinfo=cursor.tzinfo)
        antars = []
        a_cur = cursor
        months_per = yrs
        for j in range(12):
            a_sign = ((s_num - 1 + (j + 1) * step) % 12) + 1
            a_end = a_cur + timedelta(days=(yrs * 365.2425) / 12.0)
            antars.append((SIGN_NAMES[a_sign - 1], a_cur.strftime("%d-%m-%y"), a_end.strftime("%d-%m-%y")))
            a_cur = a_end

        dashas.append({
            "sign": SIGN_NAMES[s_num - 1],
            "years": yrs,
            "start": cursor.strftime("%d-%m-%y"),
            "end": end_dt.strftime("%d-%m-%y"),
            "antars": antars,
        })
        cursor = end_dt
    return dashas


def compute_varshaphal(
    natal_sun_sid: float,
    birth_utc_dt: datetime,
    lat: float,
    lon: float,
    tz_name: str,
    ayanamsha_deg: float,
    natal_asc_sign_num: int,
    ts,
    eph,
) -> dict:
    """Find the Solar Return timestamp for the current age year and compute Muntha & Mudda Dasha."""
    now_utc = datetime.now(timezone.utc)
    age = max(1, now_utc.year - birth_utc_dt.year)
    if (now_utc.month, now_utc.day) < (birth_utc_dt.month, birth_utc_dt.day):
        age = max(1, age - 1)
    target_year = birth_utc_dt.year + age
    if target_year > 2050:
        target_year = 2050

    guess_utc = datetime(target_year, birth_utc_dt.month, min(28, birth_utc_dt.day), birth_utc_dt.hour, birth_utc_dt.minute, tzinfo=timezone.utc)
    earth = eph["earth"]
    sun = eph["sun"]

    # Newton-Raphson refinement (4 iterations) to match Sun sidereal longitude
    for _ in range(4):
        t = ts.from_datetime(guess_utc)
        _, lon_s, _ = earth.at(t).observe(sun).apparent().ecliptic_latlon("date")
        cur_sid = (float(lon_s.degrees) - ayanamsha_deg) % 360.0
        delta = ((natal_sun_sid - cur_sid + 180.0) % 360.0) - 180.0
        # Sun moves ~0.9856 deg/day
        guess_utc += timedelta(days=delta / 0.985647)

    tz = ZoneInfo(tz_name)
    local_ret = guess_utc.astimezone(tz)
    t_ret = ts.from_datetime(guess_utc)

    # Muntha = (Natal Asc + Age) mod 12
    muntha_sign_num = ((natal_asc_sign_num - 1 + age) % 12) + 1

    # Compute planetary positions at solar return
    bodies = {
        "Sun": "sun", "Moon": "moon", "Mars": "mars", "Mercury": "mercury",
        "Jupiter": "jupiter barycenter", "Venus": "venus", "Saturn": "saturn barycenter",
    }
    ret_lons: dict[str, float] = {}
    for p_name, key in bodies.items():
        _, l_val, _ = earth.at(t_ret).observe(eph[key]).apparent().ecliptic_latlon("date")
        ret_lons[p_name] = (float(l_val.degrees) - ayanamsha_deg) % 360.0

    from app.services.ephemeris_service import _compute_tropical_asc_and_mc, _mean_lunar_node_trop, _mean_obliquity_deg
    ramc = (float(t_ret.gast) * 15.0 + lon) % 360.0
    asc_t, _ = _compute_tropical_asc_and_mc(ramc, _mean_obliquity_deg(float(t_ret.tt)), lat)
    ret_asc_lon = (asc_t - ayanamsha_deg) % 360.0
    ret_asc_sign_num = int(ret_asc_lon // 30.0) + 1
    rahu_sid = (_mean_lunar_node_trop(float(t_ret.tt)) - ayanamsha_deg) % 360.0
    ret_lons["Rahu"] = rahu_sid
    ret_lons["Ketu"] = (rahu_sid + 180.0) % 360.0

    houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for p_name, p_lon in ret_lons.items():
        s_n = int(p_lon // 30.0) + 1
        h_n = ((s_n - ret_asc_sign_num) % 12) + 1
        houses[h_n].append(PLANET_ABBR[p_name])

    muntha_house = ((muntha_sign_num - ret_asc_sign_num) % 12) + 1

    # Mudda Dasha (365.2425 days divided proportionally by 120-year Vimshottari)
    moon_nak = int(ret_lons["Moon"] // (360.0 / 27.0)) % 27
    start_lord = NAKSHATRA_LORDS[moon_nak]
    start_idx = DASHA_ORDER.index(start_lord)
    mudda = []
    cur_m = local_ret
    for off in range(9):
        lord = DASHA_ORDER[(start_idx + off) % 9]
        days = 365.2425 * (DASHA_YEARS[lord] / 120.0)
        end_m = cur_m + timedelta(days=days)
        p_sign = int(ret_lons[lord] // 30.0) + 1
        p_house = ((p_sign - ret_asc_sign_num) % 12) + 1
        mudda.append({
            "lord": lord,
            "start": cur_m.strftime("%b %d, %Y"),
            "end": end_m.strftime("%b %d, %Y"),
            "house": p_house,
        })
        cur_m = end_m

    sunrise, sunset, _, _ = compute_sunrise_sunset(local_ret, lat, lon, ts, eph)
    panchang = compute_panchang(ret_lons["Sun"], ret_lons["Moon"], local_ret)
    return {
        "age": age,
        "return_local_dt": local_ret,
        "asc_sign_num": ret_asc_sign_num,
        "asc_sign": SIGN_NAMES[ret_asc_sign_num - 1],
        "asc_lord": SIGN_LORDS[ret_asc_sign_num - 1],
        "moon_sign": SIGN_NAMES[int(ret_lons["Moon"] // 30.0)],
        "moon_lord": SIGN_LORDS[int(ret_lons["Moon"] // 30.0)],
        "moon_nak": NAKSHATRA_NAMES[moon_nak],
        "moon_nak_lord": NAKSHATRA_LORDS[moon_nak],
        "sunrise": sunrise,
        "sunset": sunset,
        "panchang": panchang,
        "houses": houses,
        "muntha_house": muntha_house,
        "muntha_sign": SIGN_NAMES[muntha_sign_num - 1],
        "mudda_dasha": mudda,
    }
