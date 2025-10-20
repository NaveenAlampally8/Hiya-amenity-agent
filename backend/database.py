import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

DATABASE_PATH = Path(__file__).parent.parent / "data" / "bookings.db"


def init_database():
    """Initialize the database with amenities and sample data."""
    DATABASE_PATH.parent.mkdir(exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    # Create amenities table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS amenities (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            capacity INTEGER,
            booking_duration_hours INTEGER DEFAULT 1
        )
    """
    )

    # Create bookings table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amenity_id INTEGER NOT NULL,
            resident_name TEXT NOT NULL,
            resident_unit TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            status TEXT DEFAULT 'confirmed',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (amenity_id) REFERENCES amenities (id)
        )
    """
    )

    # Insert sample amenities
    amenities = [
        ("Gym", "Fully equipped fitness center with cardio and weights", 10, 2),
        ("Pool", "Outdoor heated pool with lounge area", 20, 2),
        ("Community Room", "Large event space for gatherings and meetings", 50, 3),
        ("BBQ Area", "Outdoor grilling station with seating", 15, 3),
        ("Guest Suite", "Overnight accommodation for visitors", 2, 24),
    ]

    cursor.executemany(
        """
        INSERT OR IGNORE INTO amenities (name, description, capacity, booking_duration_hours)
        VALUES (?, ?, ?, ?)
    """,
        amenities,
    )

    conn.commit()
    conn.close()
    print(f"Database initialized at {DATABASE_PATH}")


def get_connection():
    """Get a database connection."""
    return sqlite3.connect(DATABASE_PATH)


def get_amenities() -> List[Dict]:
    """Get all available amenities."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, name, description, capacity FROM amenities")
    rows = cursor.fetchall()
    conn.close()

    return [
        {"id": row[0], "name": row[1], "description": row[2], "capacity": row[3]}
        for row in rows
    ]


def get_amenity_by_name(name: str) -> Optional[Dict]:
    """Get amenity by name (case-insensitive)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, name, description, booking_duration_hours FROM amenities WHERE LOWER(name) = LOWER(?)",
        (name,),
    )
    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            "id": row[0],
            "name": row[1],
            "description": row[2],
            "booking_duration_hours": row[3],
        }
    return None


def check_availability(
    amenity_id: int, start_time: datetime, end_time: datetime
) -> bool:
    """Check if an amenity is available for the given time slot."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*) FROM bookings
        WHERE amenity_id = ?
        AND status = 'confirmed'
        AND (
            (start_time <= ? AND end_time > ?)
            OR (start_time < ? AND end_time >= ?)
            OR (start_time >= ? AND end_time <= ?)
        )
    """,
        (
            amenity_id,
            start_time.isoformat(),
            start_time.isoformat(),
            end_time.isoformat(),
            end_time.isoformat(),
            start_time.isoformat(),
            end_time.isoformat(),
        ),
    )

    count = cursor.fetchone()[0]
    conn.close()

    return count == 0


def create_booking(
    amenity_id: int,
    resident_name: str,
    resident_unit: str,
    start_time: datetime,
    end_time: datetime,
) -> Dict:
    """Create a new booking."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO bookings (amenity_id, resident_name, resident_unit, start_time, end_time)
        VALUES (?, ?, ?, ?, ?)
    """,
        (
            amenity_id,
            resident_name,
            resident_unit,
            start_time.isoformat(),
            end_time.isoformat(),
        ),
    )

    booking_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "booking_id": booking_id,
        "amenity_id": amenity_id,
        "resident_name": resident_name,
        "resident_unit": resident_unit,
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat(),
        "status": "confirmed",
    }


def get_bookings_by_resident(resident_name: str) -> List[Dict]:
    """Get all bookings for a resident."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT b.id, a.name, b.start_time, b.end_time, b.status
        FROM bookings b
        JOIN amenities a ON b.amenity_id = a.id
        WHERE LOWER(b.resident_name) = LOWER(?)
        AND b.status = 'confirmed'
        ORDER BY b.start_time
    """,
        (resident_name,),
    )

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "booking_id": row[0],
            "amenity_name": row[1],
            "start_time": row[2],
            "end_time": row[3],
            "status": row[4],
        }
        for row in rows
    ]


def cancel_booking(booking_id: int) -> bool:
    """Cancel a booking."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE bookings SET status = 'cancelled'
        WHERE id = ? AND status = 'confirmed'
    """,
        (booking_id,),
    )

    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()

    return rows_affected > 0


if __name__ == "__main__":
    init_database()
    print("Available amenities:")
    for amenity in get_amenities():
        print(f"  - {amenity['name']}: {amenity['description']}")
