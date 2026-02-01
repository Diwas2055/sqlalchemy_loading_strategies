"""Seed data for demonstrating loading strategies."""

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.sql import (
    Author,
    Publisher,
    Category,
    Book,
    Review,
    Customer,
    Order,
    OrderItem,
)
from datetime import datetime, timedelta
import random


async def seed_database(db: AsyncSession):
    """Populate database with sample data."""

    authors = [
        Author(name="J.K. Rowling", email="jk@example.com", bio="British author"),
        Author(name="Stephen King", email="sk@example.com", bio="Horror master"),
        Author(name="Agatha Christie", email="ac@example.com", bio="Mystery queen"),
        Author(name="George Orwell", email="go@example.com", bio="Dystopian author"),
        Author(name="Jane Austen", email="ja@example.com", bio="Classic novelist"),
    ]
    db.add_all(authors)
    await db.commit()

    publishers = [
        Publisher(name="Penguin Random House", founded_year=1927),
        Publisher(name="HarperCollins", founded_year=1817),
        Publisher(name="Simon & Schuster", founded_year=1924),
        Publisher(name="Macmillan", founded_year=1843),
    ]
    db.add_all(publishers)
    await db.commit()

    categories = [
        Category(name="Fiction", description="Fictional stories"),
        Category(name="Mystery", description="Mystery and detective"),
        Category(name="Horror", description="Horror and suspense"),
        Category(name="Romance", description="Love stories"),
        Category(name="Sci-Fi", description="Science fiction"),
        Category(name="Fantasy", description="Fantasy worlds"),
    ]
    db.add_all(categories)
    await db.commit()

    books_data = [
        (
            "Harry Potter and the Philosopher's Stone",
            "9780747532699",
            19.99,
            authors[0],
            publishers[0],
        ),
        (
            "Harry Potter and the Chamber of Secrets",
            "9780747538493",
            19.99,
            authors[0],
            publishers[0],
        ),
        (
            "Harry Potter and the Prisoner of Azkaban",
            "9780747542155",
            21.99,
            authors[0],
            publishers[0],
        ),
        ("The Shining", "9780307743657", 16.99, authors[1], publishers[1]),
        ("It", "9781501142970", 18.99, authors[1], publishers[1]),
        (
            "Murder on the Orient Express",
            "9780062693662",
            14.99,
            authors[2],
            publishers[2],
        ),
        ("1984", "9780451524935", 15.99, authors[3], publishers[3]),
        ("Animal Farm", "9780451526342", 12.99, authors[3], publishers[3]),
        ("Pride and Prejudice", "9780141439518", 11.99, authors[4], publishers[0]),
        ("Emma", "9780141439587", 13.99, authors[4], publishers[0]),
    ]

    books = []
    for title, isbn, price, author, publisher in books_data:
        book = Book(
            title=title,
            isbn=isbn,
            price=price,
            author_id=author.id,
            publisher_id=publisher.id,
            published_date=datetime.now() - timedelta(days=random.randint(100, 10000)),
        )
        books.append(book)

    db.add_all(books)
    await db.commit()

    # Assign categories to books
    category_map = {
        0: [5],  # Harry Potter 1 - Fantasy
        1: [5],  # Harry Potter 2 - Fantasy
        2: [5],  # Harry Potter 3 - Fantasy
        3: [2, 0],  # The Shining - Horror, Fiction
        4: [2, 0],  # It - Horror, Fiction
        5: [1, 0],  # Murder on Orient Express - Mystery, Fiction
        6: [0, 4],  # 1984 - Fiction, Sci-Fi
        7: [0],  # Animal Farm - Fiction
        8: [0, 3],  # Pride and Prejudice - Fiction, Romance
        9: [0, 3],  # Emma - Fiction, Romance
    }

    for i, book in enumerate(books):
        book.categories = [categories[j] for j in category_map.get(i, [])]

    await db.commit()

    # Create reviews (many per book to demonstrate N+1 problem)
    reviews = []
    for book in books:
        for i in range(5):  # 5 reviews per book
            review = Review(
                book_id=book.id,
                reviewer_name=f"Reviewer {i + 1}",
                rating=random.randint(3, 5),
                comment=f"Great book! Really enjoyed reading this. Review {i + 1}",
            )
            reviews.append(review)

    db.add_all(reviews)
    await db.commit()

    # Create customers
    customers = [
        Customer(name="Alice Johnson", email="alice@example.com"),
        Customer(name="Bob Smith", email="bob@example.com"),
        Customer(name="Carol White", email="carol@example.com"),
        Customer(name="David Brown", email="david@example.com"),
        Customer(name="Eve Davis", email="eve@example.com"),
    ]
    db.add_all(customers)
    await db.commit()

    # Create orders with items
    for customer in customers:
        for _ in range(3):  # 3 orders per customer
            # Select random books
            order_books = random.sample(books, k=random.randint(1, 4))
            total = 0
            items = []

            for book in order_books:
                qty = random.randint(1, 3)
                price = book.price
                total += qty * price

                item = OrderItem(
                    book_id=book.id,
                    quantity=qty,
                    unit_price=price,
                )
                items.append(item)

            order = Order(
                customer_id=customer.id,
                total_amount=total,
                items=items,
            )
            db.add(order)

    await db.commit()

    print("Database seeded successfully!")
    print(f"- {len(authors)} authors")
    print(f"- {len(publishers)} publishers")
    print(f"- {len(categories)} categories")
    print(f"- {len(books)} books")
    print(f"- {len(reviews)} reviews")
    print(f"- {len(customers)} customers")
    print(f"- {len(customers) * 3} orders")
