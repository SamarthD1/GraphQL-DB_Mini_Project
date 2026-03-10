import graphene
from datetime import datetime
import os
import uuid
from neo4j import GraphDatabase, TRUST_ALL_CERTIFICATES
from dotenv import load_dotenv

load_dotenv()

# Database Setup
uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
user = os.getenv("NEO4J_USERNAME", "neo4j")
password = os.getenv("NEO4J_PASSWORD", "password")
db_name = os.getenv("NEO4J_DATABASE") 
driver = GraphDatabase.driver(uri, auth=(user, password), trust=TRUST_ALL_CERTIFICATES, encrypted=True, max_connection_lifetime=60)

# --- Database Models (Mapped to GraphQL Types) ---

class Author(graphene.ObjectType):
    id = graphene.ID()
    name = graphene.String()
    biography = graphene.String()
    birth_year = graphene.Int()
    books = graphene.List(lambda: Book)

    def resolve_books(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (a:Author {id: $id})-[:AUTHORED]->(b:Book) RETURN b", id=parent["id"])
            return [dict(record["b"]) for record in result]

class Category(graphene.ObjectType):
    id = graphene.ID()
    name = graphene.String()
    description = graphene.String()

class Fine(graphene.ObjectType):
    id = graphene.ID()
    amount = graphene.Float()
    reason = graphene.String()
    paid_date = graphene.String() # Maps to paidDate in GraphQL

class Borrow(graphene.ObjectType):
    id = graphene.ID()
    borrow_date = graphene.String() # Maps to borrowDate in GraphQL
    due_date = graphene.String()    # Maps to dueDate in GraphQL
    return_date = graphene.String() # Maps to returnDate in GraphQL
    status = graphene.String()
    book = graphene.Field(lambda: Book)
    patron = graphene.Field(lambda: Patron)

    def resolve_book(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (br:Borrow {id: $id})-[:BOOK_BORROWED]->(b:Book) RETURN b", id=parent["id"])
            record = result.single()
            return dict(record["b"]) if record else None

    def resolve_patron(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (br:Borrow {id: $id})<-[:PATRON_BORROWED]-(p:Patron) RETURN p", id=parent["id"])
            record = result.single()
            return dict(record["p"]) if record else None

class Book(graphene.ObjectType):
    id = graphene.ID()
    isbn = graphene.String()
    title = graphene.String()
    publisher = graphene.String()
    total_copies = graphene.Int()
    available = graphene.Int()
    author = graphene.Field(Author)
    category = graphene.Field(Category)

    def resolve_author(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (b:Book {id: $id})<-[:AUTHORED]-(a:Author) RETURN a", id=parent["id"])
            record = result.single()
            return dict(record["a"]) if record else None

    def resolve_category(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (b:Book {id: $id})-[:IN_CATEGORY]->(c:Category) RETURN c", id=parent["id"])
            record = result.single()
            return dict(record["c"]) if record else None

class Patron(graphene.ObjectType):
    id = graphene.ID()
    name = graphene.String()
    email = graphene.String()
    membership_date = graphene.String()
    membership_type = graphene.String()
    borrows = graphene.List(Borrow)
    fines = graphene.List(Fine)

    def resolve_borrows(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (p:Patron {id: $id})-[:PATRON_BORROWED]->(br) RETURN br", id=parent["id"])
            return [dict(record["br"]) for record in result]

    def resolve_fines(parent, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (p:Patron {id: $id})-[:HAS_FINE]->(f) RETURN f", id=parent["id"])
            return [dict(record["f"]) for record in result]

# --- Mutation Input Types (To match Step 2's requested structure) ---

class BorrowInput(graphene.InputObjectType):
    book_id = graphene.ID(required=True)
    patron_id = graphene.ID(required=True)
    due_date = graphene.String(required=True)

class ReturnInput(graphene.InputObjectType):
    borrow_id = graphene.ID(required=True)

# --- Mutations ---

class CreateBorrow(graphene.Mutation):
    class Arguments:
        input = BorrowInput(required=True)

    borrow = graphene.Field(Borrow)

    def mutate(self, info, input):
        borrow_date = datetime.now().strftime("%Y-%m-%d")
        borrow_id = str(uuid.uuid4())
        with driver.session(database=db_name) as session:
            result = session.run("""
                MATCH (b:Book {id: $bookId}) WHERE b.available > 0
                MATCH (p:Patron {id: $patronId})
                SET b.available = b.available - 1
                CREATE (br:Borrow {
                    id: $borrowId, 
                    borrow_date: $borrowDate, 
                    due_date: $dueDate, 
                    status: 'borrowed'
                })
                CREATE (p)-[:PATRON_BORROWED]->(br)
                CREATE (br)-[:BOOK_BORROWED]->(b)
                RETURN br
            """, bookId=input.book_id, patronId=input.patron_id, 
               dueDate=input.due_date, borrowDate=borrow_date, borrowId=borrow_id)
            
            record = result.single()
            if not record:
                raise Exception("Book not available or Patron not found")
            return CreateBorrow(borrow=dict(record["br"]))

class ReturnBook(graphene.Mutation):
    class Arguments:
        input = ReturnInput(required=True)

    borrow = graphene.Field(Borrow)

    def mutate(self, info, input):
        return_date = datetime.now().strftime("%Y-%m-%d")
        with driver.session(database=db_name) as session:
            result = session.run("""
                MATCH (br:Borrow {id: $borrowId})-[:BOOK_BORROWED]->(b:Book)
                MATCH (p:Patron)-[:PATRON_BORROWED]->(br)
                SET br.return_date = $returnDate, 
                    br.status = 'returned', 
                    b.available = b.available + 1
                WITH br, b, p, duration.between(date(br.due_date), date($returnDate)).days as lateDays
                FOREACH (ignoreMe IN CASE WHEN lateDays > 0 THEN [1] ELSE [] END |
                    CREATE (f:Fine {
                        id: apoc.create.uuid(), 
                        amount: toFloat(lateDays) * 5.0, 
                        reason: 'Late return of ' + b.title, 
                        paid_date: ''
                    })
                    CREATE (p)-[:HAS_FINE]->(f)
                )
                RETURN br
            """, borrowId=input.borrow_id, returnDate=return_date)
            
            record = result.single()
            if not record:
                raise Exception("Borrow record not found")
            return ReturnBook(borrow=dict(record["br"]))

class Mutation(graphene.ObjectType):
    create_borrow = CreateBorrow.Field()
    return_book = ReturnBook.Field()

# --- Query ---

class Query(graphene.ObjectType):
    available_books = graphene.List(Book)
    overdue_borrows = graphene.List(Borrow)
    patron = graphene.Field(Patron, id=graphene.ID(required=True))

    def resolve_available_books(self, info):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (b:Book) WHERE b.available > 0 RETURN b")
            return [dict(record["b"]) for record in result]

    def resolve_overdue_borrows(self, info):
        today = datetime.now().strftime("%Y-%m-%d")
        with driver.session(database=db_name) as session:
            result = session.run("""
                MATCH (br:Borrow) 
                WHERE br.status = 'borrowed' AND br.due_date < $today 
                RETURN br
            """, today=today)
            return [dict(record["br"]) for record in result]

    def resolve_patron(self, info, id):
        with driver.session(database=db_name) as session:
            result = session.run("MATCH (p:Patron {id: $id}) RETURN p", id=id)
            record = result.single()
            return dict(record["p"]) if record else None

schema = graphene.Schema(query=Query, mutation=Mutation)
