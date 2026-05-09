"""
Limkokwing University Library System
PROG315 - Object-Oriented Programming 2
Part B: Asynchronous Library API Simulation using asyncio

This script simulates a library API with async/await to handle
multiple users borrowing and returning books at the same time.
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Optional


# ─────────────────────────────────────────────
#  DATA STORE  (in-memory, acts as our "database")
# ─────────────────────────────────────────────

BOOKS: dict[str, dict] = {
    "B001": {"id": "B001", "title": "Clean Code",        "author": "Robert C. Martin",  "category": "Programming", "available": True},
    "B002": {"id": "B002", "title": "The Pragmatic Programmer", "author": "Andrew Hunt","category": "Programming", "available": True},
    "B003": {"id": "B003", "title": "Design Patterns",   "author": "Gang of Four",       "category": "Software Engineering", "available": True},
    "B004": {"id": "B004", "title": "Python Crash Course","author": "Eric Matthes",      "category": "Programming", "available": True},
    "B005": {"id": "B005", "title": "Atomic Habits",     "author": "James Clear",        "category": "Self-Help",   "available": True},
}

BORROWED_RECORDS: dict[str, dict] = {}   # key: "{user_id}_{book_id}"
FINES: dict[str, float] = {}             # key: user_id, value: fine amount (USD)


# ─────────────────────────────────────────────
#  HELPER: simulate async network / DB delay
# ─────────────────────────────────────────────

async def _async_delay(seconds: float = 0.3) -> None:
    """Simulates an async I/O delay (e.g., database query or network call)."""
    await asyncio.sleep(seconds)


# ─────────────────────────────────────────────
#  ENDPOINT 1 – GET /books  (Search Books)
# ─────────────────────────────────────────────

async def get_books(
    title: Optional[str] = None,
    author: Optional[str] = None,
    category: Optional[str] = None
) -> dict:
    """
    Simulates: GET /books?title=...&author=...&category=...
    Purpose  : Search for books by title, author, or category.
    Input    : Optional keyword filters (title, author, category).
    Output   : List of matching books with availability status.
    """
    await _async_delay(0.2)

    results = list(BOOKS.values())

    if title:
        results = [b for b in results if title.lower() in b["title"].lower()]
    if author:
        results = [b for b in results if author.lower() in b["author"].lower()]
    if category:
        results = [b for b in results if category.lower() in b["category"].lower()]

    return {
        "status": 200,
        "endpoint": "GET /books",
        "count": len(results),
        "books": results
    }


# ─────────────────────────────────────────────
#  ENDPOINT 2 – POST /borrow  (Borrow a Book)
# ─────────────────────────────────────────────

async def borrow_book(user_id: str, book_id: str) -> dict:
    """
    Simulates: POST /borrow
    Purpose  : Allows a user to borrow an available book.
    Input    : user_id (str), book_id (str)
    Output   : Confirmation message with due date, or error if unavailable.
    """
    await _async_delay(0.3)

    if book_id not in BOOKS:
        return {"status": 404, "endpoint": "POST /borrow", "error": f"Book '{book_id}' not found."}

    book = BOOKS[book_id]

    if not book["available"]:
        return {"status": 409, "endpoint": "POST /borrow", "error": f"Book '{book['title']}' is currently unavailable."}

    # Mark book as borrowed
    book["available"] = False
    due_date = datetime.now() + timedelta(days=14)
    record_key = f"{user_id}_{book_id}"

    BORROWED_RECORDS[record_key] = {
        "user_id": user_id,
        "book_id": book_id,
        "book_title": book["title"],
        "borrow_date": datetime.now().strftime("%Y-%m-%d"),
        "due_date": due_date.strftime("%Y-%m-%d"),
    }

    return {
        "status": 200,
        "endpoint": "POST /borrow",
        "message": f"Book '{book['title']}' successfully borrowed by user '{user_id}'.",
        "due_date": due_date.strftime("%Y-%m-%d")
    }


# ─────────────────────────────────────────────
#  ENDPOINT 3 – POST /return  (Return a Book)
# ─────────────────────────────────────────────

async def return_book(user_id: str, book_id: str) -> dict:
    """
    Simulates: POST /return
    Purpose  : Allows a user to return a borrowed book.
    Input    : user_id (str), book_id (str)
    Output   : Return confirmation, and any fine if the book is overdue.
    """
    await _async_delay(0.3)

    record_key = f"{user_id}_{book_id}"

    if record_key not in BORROWED_RECORDS:
        return {"status": 404, "endpoint": "POST /return", "error": f"No active borrow record for user '{user_id}' and book '{book_id}'."}

    record = BORROWED_RECORDS.pop(record_key)
    BOOKS[book_id]["available"] = True

    # Check for overdue fine
    due_date = datetime.strptime(record["due_date"], "%Y-%m-%d")
    today = datetime.now()
    fine: float = 0.0

    if today > due_date:
        days_late = (today - due_date).days
        fine = round(days_late * 0.50, 2)   # $0.50 per day late
        FINES[user_id] = FINES.get(user_id, 0.0) + fine

    response = {
        "status": 200,
        "endpoint": "POST /return",
        "message": f"Book '{record['book_title']}' returned successfully by user '{user_id}'.",
    }

    if fine > 0:
        response["fine"] = f"${fine:.2f} overdue fine added to your account."

    return response


# ─────────────────────────────────────────────
#  ENDPOINT 4 – GET /overdue  (Check Overdue Books)
# ─────────────────────────────────────────────

async def get_overdue_books() -> dict:
    """
    Simulates: GET /overdue
    Purpose  : Lists all currently overdue books and any associated fines.
    Input    : None
    Output   : List of overdue borrow records with fine amounts.
    """
    await _async_delay(0.2)

    today = datetime.now()
    overdue: list[dict] = []

    for record in BORROWED_RECORDS.values():
        due_date = datetime.strptime(record["due_date"], "%Y-%m-%d")
        if today > due_date:
            days_late = (today - due_date).days
            fine = round(days_late * 0.50, 2)
            overdue.append({**record, "days_late": days_late, "estimated_fine": f"${fine:.2f}"})

    return {
        "status": 200,
        "endpoint": "GET /overdue",
        "overdue_count": len(overdue),
        "overdue_books": overdue
    }


# ─────────────────────────────────────────────
#  PRETTY PRINT HELPER
# ─────────────────────────────────────────────

def print_response(label: str, response: dict) -> None:
    print(f"\n{'='*55}")
    print(f"  {label}")
    print(f"{'='*55}")
    print(json.dumps(response, indent=2))


# ─────────────────────────────────────────────
#  SIMULATION 1 – Basic Endpoint Demo
# ─────────────────────────────────────────────

async def demo_basic_endpoints() -> None:
    print("\n" + "★"*55)
    print("  SIMULATION 1: Basic API Endpoint Demonstrations")
    print("★"*55)

    # 1. Search all books
    result = await get_books()
    print_response("GET /books — All Books", result)

    # 2. Search by category
    result = await get_books(category="Programming")
    print_response("GET /books?category=Programming", result)

    # 3. Borrow a book
    result = await borrow_book(user_id="student_01", book_id="B001")
    print_response("POST /borrow — student_01 borrows B001", result)

    # 4. Try to borrow the same book again (conflict)
    result = await borrow_book(user_id="student_02", book_id="B001")
    print_response("POST /borrow — student_02 tries B001 (already taken)", result)

    # 5. Return the book
    result = await return_book(user_id="student_01", book_id="B001")
    print_response("POST /return — student_01 returns B001", result)

    # 6. Check overdue
    result = await get_overdue_books()
    print_response("GET /overdue — Check Overdue Books", result)


# ─────────────────────────────────────────────
#  SIMULATION 2 – Multiple Users Concurrently
# ─────────────────────────────────────────────

async def user_session(user_id: str, book_id: str, delay: float) -> None:
    """Simulates a single user borrowing then returning a book with a small delay."""
    await asyncio.sleep(delay)   # stagger user start times

    print(f"\n  [{user_id}] → Attempting to borrow book {book_id}...")
    borrow_result = await borrow_book(user_id, book_id)
    print(f"  [{user_id}] ← {borrow_result['message'] if 'message' in borrow_result else borrow_result['error']}")

    if borrow_result["status"] == 200:
        await asyncio.sleep(0.5)   # simulate some time passing
        print(f"\n  [{user_id}] → Returning book {book_id}...")
        return_result = await return_book(user_id, book_id)
        print(f"  [{user_id}] ← {return_result['message']}")


async def demo_concurrent_users() -> None:
    print("\n" + "★"*55)
    print("  SIMULATION 2: Multiple Users Accessing Concurrently")
    print("★"*55)
    print("  (5 users try to borrow books at the same time)\n")

    # All 5 tasks launched simultaneously with asyncio.gather
    await asyncio.gather(
        user_session("Alice",   "B002", delay=0.0),
        user_session("Bob",     "B003", delay=0.1),
        user_session("Charlie", "B002", delay=0.0),   # conflicts with Alice on B002
        user_session("Diana",   "B004", delay=0.2),
        user_session("Eve",     "B005", delay=0.0),
    )

    print("\n  ✔  Concurrent session complete.")
    final_books = await get_books()
    print_response("GET /books — Final Availability After Concurrent Session", final_books)


# ─────────────────────────────────────────────
#  MAIN ENTRY POINT
# ─────────────────────────────────────────────

async def main() -> None:
    print("\n" + "▓"*55)
    print("  Limkokwing Library API — Async Simulation")
    print("  PROG315 | Object-Oriented Programming 2")
    print("▓"*55)

    await demo_basic_endpoints()
    await demo_concurrent_users()

    print("\n" + "▓"*55)
    print("  All simulations completed successfully.")
    print("▓"*55 + "\n")


if __name__ == "__main__":
    asyncio.run(main())