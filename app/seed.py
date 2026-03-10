from neo4j import GraphDatabase
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()

uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
user = os.getenv("NEO4J_USERNAME", "neo4j")
password = os.getenv("NEO4J_PASSWORD", "password")
db_name = os.getenv("NEO4J_DATABASE", "neo4j")

def seed_database():
    driver = GraphDatabase.driver(uri, auth=(user, password))
    with driver.session(database=db_name) as session:
        print("Cleaning database...")
        session.run("MATCH (n) DETACH DELETE n")

        print("Seeding Categories...")
        categories = [
            ("1", "Science Fiction", "Futuristic and technological themes"),
            ("2", "Fantasy", "Magical and supernatural elements"),
            ("3", "Philosophy", "Deep thoughts and logic"),
            ("4", "History", "Events of the past"),
            ("5", "Technology", "Modern computing and hardware"),
            ("6", "Mystery", "Crime and suspense"),
            ("7", "Biography", "Life stories of famous people")
        ]
        for cid, name, desc in categories:
            session.run("CREATE (:Category {id: $id, name: $name, description: $desc})", id=cid, name=name, desc=desc)

        print("Seeding Authors...")
        authors = [
            ("1", "Raj", "A master of science fiction.", 1920),
            ("2", "Rohan", "High fantasy pioneer.", 1892),
            ("3", "Srinivas", "Classical Greek philosopher.", -470),
            ("4", "Gautham", "English novelist and critic.", 1903),
            ("5", "Varun", "Author of The Lord of the Rings.", 1892),
            ("6", "Ishan", "Biochemistry professor and prolific writer.", 1920),
            ("7", "Steven", "Master of horror and suspense.", 1947),
            ("8", "Agent", "The Queen of Mystery.", 1890)
        ]
        for aid, name, bio, birth in authors:
            session.run("CREATE (:Author {id: $id, name: $name, biography: $bio, birth_year: $birth})", id=aid, name=name, bio=bio, birth=birth)

        print("Seeding Books...")
        books = [
            ("1", "978-0553293357", "Foundation", "Gnome Press", 5, 4, "1", "1"),
            ("2", "978-0618260300", "The Hobbit", "George Allen & Unwin", 3, 3, "2", "2"),
            ("3", "978-0451524935", "1984", "Secker & Warburg", 10, 8, "4", "6"),
            ("4", "978-0007447831", "Animal Farm", "Secker & Warburg", 4, 4, "4", "6"),
            ("5", "978-0345339706", "The Fellowship of the Ring", "Allen & Unwin", 6, 5, "5", "2"),
            ("6", "978-0345339713", "The Two Towers", "Allen & Unwin", 6, 6, "5", "2"),
            ("7", "978-0553293358", "I, Robot", "Gnome Press", 8, 8, "6", "5"),
            ("8", "978-0451167316", "The Shining", "Doubleday", 5, 4, "7", "6"),
            ("9", "978-0062073488", "Murder on the Orient Express", "Collins Crime Club", 7, 7, "8", "6")
        ]
        for bid, isbn, title, pub, total, avail, aid, cid in books:
            session.run("""
                MATCH (a:Author {id: $aid})
                MATCH (c:Category {id: $cid})
                CREATE (b:Book {id: $id, isbn: $isbn, title: $title, publisher: $pub, total_copies: $total, available: $avail})
                CREATE (a)-[:AUTHORED]->(b)
                CREATE (b)-[:IN_CATEGORY]->(c)
            """, id=bid, isbn=isbn, title=title, pub=pub, total=total, avail=avail, aid=aid, cid=cid)

        print("Seeding Patrons...")
        patrons = [
            ("1", "Chaitanya", "chaitanya@example.com", "2023-01-15", "premium"),
            ("2", "Navin", "navin@example.com", "2023-05-20", "standard"),
            ("3", "Sarah ", "sarah@gmail.com", "2024-02-10", "standard"),
            ("4", " Visvas", "mchen@corp.com", "2022-11-05", "premium"),
            ("5", "Viswanath", "elena.r@library.it", "2023-09-30", "standard")
        ]
        for pid, name, email, date, mtype in patrons:
            session.run("""
                CREATE (:Patron {
                    id: $id, 
                    name: $name, 
                    email: $email, 
                    membership_date: $date, 
                    membership_type: $mtype
                })
            """, id=pid, name=name, email=email, date=date, mtype=mtype)

        print("Seeding Borrows...")
        # 1. Overdue Borrow
        session.run("""
            MATCH (p:Patron {id: '1'}), (b:Book {id: '1'})
            CREATE (br:Borrow {
                id: 'borrow-overdue-1',
                borrow_date: '2024-01-01',
                due_date: '2024-01-15',
                status: 'borrowed'
            })
            CREATE (p)-[:PATRON_BORROWED]->(br)
            CREATE (br)-[:BOOK_BORROWED]->(b)
        """)

        # 2. Active Normal Borrow
        session.run("""
            MATCH (p:Patron {id: '2'}), (b:Book {id: '8'})
            CREATE (br:Borrow {
                id: 'borrow-active-1',
                borrow_date: '2026-02-20',
                due_date: '2026-03-20',
                status: 'borrowed'
            })
            CREATE (p)-[:PATRON_BORROWED]->(br)
            CREATE (br)-[:BOOK_BORROWED]->(b)
        """)

        # 3. Returned Borrow (with fine history potential)
        session.run("""
            MATCH (p:Patron {id: '4'}), (b:Book {id: '3'})
            CREATE (br:Borrow {
                id: 'borrow-returned-1',
                borrow_date: '2025-10-01',
                due_date: '2025-10-15',
                return_date: '2025-10-14',
                status: 'returned'
            })
            CREATE (p)-[:PATRON_BORROWED]->(br)
            CREATE (br)-[:BOOK_BORROWED]->(b)
        """)

        # 4. Another Active Borrow
        session.run("""
            MATCH (p:Patron {id: '4'}), (b:Book {id: '5'})
            CREATE (br:Borrow {
                id: 'borrow-active-2',
                borrow_date: '2026-02-15',
                due_date: '2026-03-15',
                status: 'borrowed'
            })
            CREATE (p)-[:PATRON_BORROWED]->(br)
            CREATE (br)-[:BOOK_BORROWED]->(b)
        """)

        print("✅ Seeding complete! 📚")
    driver.close()

if __name__ == "__main__":
    seed_database()
