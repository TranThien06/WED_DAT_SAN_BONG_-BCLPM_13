import os

# Root directory of backend (website booking footbal/backend)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Database path (website booking footbal/backend/data/football_booking.db)
DB_PATH = os.path.join(BASE_DIR, "data", "football_booking.db")
