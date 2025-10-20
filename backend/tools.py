from datetime import datetime, timedelta
from typing import Dict, List, Optional
import database as db
from dateutil import parser
import re

# Tool definitions for OpenAI function calling
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_amenities",
            "description": "Get a list of all available amenities in the building that residents can book.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check if a specific amenity is available at a given date and time. Returns availability status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amenity_name": {
                        "type": "string",
                        "description": "The name of the amenity (e.g., 'Gym', 'Pool', 'Community Room')",
                    },
                    "date": {
                        "type": "string",
                        "description": "The date in YYYY-MM-DD format or relative terms like 'today', 'tomorrow'",
                    },
                    "time": {
                        "type": "string",
                        "description": "The time in 24-hour format (HH:MM) or 12-hour format with AM/PM (e.g., '7:00 PM', '19:00')",
                    },
                },
                "required": ["amenity_name", "date", "time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_booking",
            "description": "Create a new booking for an amenity. Only call this after confirming availability and getting user confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amenity_name": {
                        "type": "string",
                        "description": "The name of the amenity to book",
                    },
                    "resident_name": {
                        "type": "string",
                        "description": "The name of the resident making the booking",
                    },
                    "resident_unit": {
                        "type": "string",
                        "description": "The unit number of the resident (e.g., '304', 'A12')",
                    },
                    "date": {
                        "type": "string",
                        "description": "The date in YYYY-MM-DD format",
                    },
                    "time": {
                        "type": "string",
                        "description": "The start time in 24-hour format (HH:MM)",
                    },
                },
                "required": [
                    "amenity_name",
                    "resident_name",
                    "resident_unit",
                    "date",
                    "time",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_my_bookings",
            "description": "Get all current bookings for a resident.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resident_name": {
                        "type": "string",
                        "description": "The name of the resident",
                    }
                },
                "required": ["resident_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_booking",
            "description": "Cancel an existing booking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_id": {
                        "type": "integer",
                        "description": "The ID of the booking to cancel",
                    }
                },
                "required": ["booking_id"],
            },
        },
    },
]


def parse_date(date_str: str) -> datetime:
    """Parse date string, handling relative dates like 'today', 'tomorrow'."""
    date_str = date_str.lower().strip()
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    if date_str in ["today", "tonight"]:
        return today
    elif date_str == "tomorrow":
        return today + timedelta(days=1)
    elif "next" in date_str and "week" in date_str:
        return today + timedelta(days=7)
    else:
        try:
            return parser.parse(date_str).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        except:
            return today


def parse_time(time_str: str) -> int:
    """Parse time string and return hour (0-23)."""
    time_str_original = time_str.lower().strip()

    # Handle 12-hour format with AM/PM
    if "pm" in time_str_original or "am" in time_str_original:
        is_pm = "pm" in time_str_original
        is_am = "am" in time_str_original

        # Remove AM/PM for parsing
        time_str_clean = time_str_original.replace("pm", "").replace("am", "").strip()

        try:
            hour = int(time_str_clean.split(":")[0])
            minute = int(time_str_clean.split(":")[1]) if ":" in time_str_clean else 0

            if is_pm and hour != 12:
                hour += 12
            elif is_am and hour == 12:
                hour = 0

            return hour, minute
        except:
            return 19, 0  # Default to 7 PM

    # Handle 24-hour format
    try:
        parts = time_str_original.split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        return hour, minute
    except:
        return 19, 0  # Default to 7 PM


def list_amenities() -> Dict:
    """List all available amenities."""
    amenities = db.get_amenities()
    return {"success": True, "amenities": amenities}


def check_availability(amenity_name: str, date: str, time: str) -> Dict:
    """Check if an amenity is available at a specific date and time."""
    # Get amenity
    amenity = db.get_amenity_by_name(amenity_name)
    if not amenity:
        return {
            "success": False,
            "error": f"Amenity '{amenity_name}' not found. Available amenities: {', '.join([a['name'] for a in db.get_amenities()])}",
        }

    # Parse date and time
    booking_date = parse_date(date)
    hour, minute = parse_time(time)

    start_time = booking_date.replace(hour=hour, minute=minute)
    end_time = start_time + timedelta(hours=amenity["booking_duration_hours"])

    # Check if in the past
    if start_time < datetime.now():
        return {
            "success": False,
            "error": "Cannot book amenities in the past",
            "available": False,
        }

    # Check availability
    is_available = db.check_availability(amenity["id"], start_time, end_time)

    return {
        "success": True,
        "available": is_available,
        "amenity": amenity["name"],
        "start_time": start_time.strftime("%Y-%m-%d %I:%M %p"),
        "end_time": end_time.strftime("%Y-%m-%d %I:%M %p"),
        "duration_hours": amenity["booking_duration_hours"],
    }


def create_booking(
    amenity_name: str, resident_name: str, resident_unit: str, date: str, time: str
) -> Dict:
    """Create a new booking."""
    # Get amenity
    amenity = db.get_amenity_by_name(amenity_name)
    if not amenity:
        return {"success": False, "error": f"Amenity '{amenity_name}' not found"}

    # Parse date and time
    booking_date = parse_date(date)
    hour, minute = parse_time(time)

    start_time = booking_date.replace(hour=hour, minute=minute)
    end_time = start_time + timedelta(hours=amenity["booking_duration_hours"])

    # Check availability first
    if not db.check_availability(amenity["id"], start_time, end_time):
        return {
            "success": False,
            "error": "This time slot is not available",
            "available": False,
        }

    # Create booking
    booking = db.create_booking(
        amenity["id"], resident_name, resident_unit, start_time, end_time
    )

    return {
        "success": True,
        "booking": booking,
        "message": f"Successfully booked {amenity['name']} for {start_time.strftime('%A, %B %d at %I:%M %p')}",
    }


def get_my_bookings(resident_name: str) -> Dict:
    """Get all bookings for a resident."""
    bookings = db.get_bookings_by_resident(resident_name)

    return {"success": True, "bookings": bookings, "count": len(bookings)}


def cancel_booking(booking_id: int) -> Dict:
    """Cancel a booking."""
    success = db.cancel_booking(booking_id)

    if success:
        return {"success": True, "message": f"Booking #{booking_id} has been cancelled"}
    else:
        return {"success": False, "error": "Booking not found or already cancelled"}


# Function mapping for tool execution
FUNCTION_MAP = {
    "list_amenities": list_amenities,
    "check_availability": check_availability,
    "create_booking": create_booking,
    "get_my_bookings": get_my_bookings,
    "cancel_booking": cancel_booking,
}


def execute_function(function_name: str, arguments: Dict) -> Dict:
    """Execute a tool function by name."""
    if function_name not in FUNCTION_MAP:
        return {"success": False, "error": f"Unknown function: {function_name}"}

    try:
        return FUNCTION_MAP[function_name](**arguments)
    except Exception as e:
        return {"success": False, "error": str(e)}
