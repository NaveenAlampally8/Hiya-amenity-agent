#!/usr/bin/env python3
"""
System test script to verify all components are working.
Run this after setup to ensure everything is configured correctly.
"""

import os
import sys
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(__file__))


def test_environment():
    """Test environment variables are set."""
    print("Testing environment configuration...")
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("❌ OPENAI_API_KEY not set in environment")
        print("   Create a .env file with your API key")
        return False

    if not api_key.startswith("sk-"):
        print("❌ OPENAI_API_KEY appears invalid")
        return False

    print("✅ Environment variables configured")
    return True


def test_database():
    """Test database initialization and queries."""
    print("\nTesting database...")
    try:
        import database as db

        # Initialize database
        db.init_database()

        # Check amenities
        amenities = db.get_amenities()
        if len(amenities) != 5:
            print(f"❌ Expected 5 amenities, found {len(amenities)}")
            return False

        expected_amenities = [
            "Gym",
            "Pool",
            "Community Room",
            "BBQ Area",
            "Guest Suite",
        ]
        found_amenities = [a["name"] for a in amenities]

        for expected in expected_amenities:
            if expected not in found_amenities:
                print(f"❌ Missing amenity: {expected}")
                return False

        # Test amenity lookup
        gym = db.get_amenity_by_name("gym")
        if not gym or gym["name"] != "Gym":
            print("❌ Amenity lookup failed")
            return False

        # Test availability check
        tomorrow = datetime.now() + timedelta(days=1)
        start = tomorrow.replace(hour=19, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=2)

        available = db.check_availability(gym["id"], start, end)
        if not available:
            print("❌ Availability check failed (expected available)")
            return False

        print("✅ Database working correctly")
        return True

    except Exception as e:
        print(f"❌ Database error: {e}")
        return False


def test_tools():
    """Test tool functions."""
    print("\nTesting tool functions...")
    try:
        import tools

        # Test list_amenities
        result = tools.list_amenities()
        if not result["success"] or len(result["amenities"]) != 5:
            print("❌ list_amenities failed")
            return False

        # Test date/time parsing
        from datetime import datetime

        date = tools.parse_date("tomorrow")
        if date.date() != (datetime.now() + timedelta(days=1)).date():
            print("❌ Date parsing failed")
            return False

        hour, minute = tools.parse_time("7pm")
        if hour != 19 or minute != 0:
            print("❌ Time parsing failed")
            return False

        # Test availability check
        result = tools.check_availability("Gym", "tomorrow", "7pm")
        if not result["success"] or not result["available"]:
            print("❌ Availability check failed")
            return False

        print("✅ Tool functions working correctly")
        return True

    except Exception as e:
        print(f"❌ Tools error: {e}")
        return False


def test_openai_connection():
    """Test OpenAI API connection."""
    print("\nTesting OpenAI API connection...")
    try:
        from dotenv import load_dotenv
        from openai import OpenAI

        load_dotenv()
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        # Test simple completion
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": "Say 'test successful' in exactly those words",
                }
            ],
            max_tokens=10,
        )

        if not response.choices[0].message.content:
            print("❌ OpenAI API response invalid")
            return False

        print("✅ OpenAI API connection working")
        return True

    except Exception as e:
        print(f"❌ OpenAI API error: {e}")
        print("   Check your API key and internet connection")
        return False


def test_agent():
    """Test agent conversation flow."""
    print("\nTesting agent conversation...")
    try:
        import agent

        conversation_agent = agent.get_agent()

        # Test simple query
        response = conversation_agent.process_message("What amenities are available?")

        if not response or len(response) < 10:
            print("❌ Agent response too short or empty")
            return False

        # Check if agent mentions amenities
        if "gym" not in response.lower() and "pool" not in response.lower():
            print("⚠️  Agent response may not include amenities list")
            print(f"   Response: {response[:100]}...")

        print("✅ Agent conversation working")
        return True

    except Exception as e:
        print(f"❌ Agent error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 50)
    print("AMENITY BOOKING VOICE AGENT - SYSTEM TEST")
    print("=" * 50)

    tests = [
        ("Environment", test_environment),
        ("Database", test_database),
        ("Tools", test_tools),
        ("OpenAI Connection", test_openai_connection),
        ("Agent", test_agent),
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False

    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n All tests passed! System is ready to use.")
        # print("\nNext steps:")
        # print("1. Start the backend: python main.py")
        # print("2. Open frontend: http://localhost:8080")
        # print("3. Start testing voice interactions!")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv

    load_dotenv()

    sys.exit(main())
