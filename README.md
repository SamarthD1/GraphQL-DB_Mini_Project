# 📚 Librarian Book Tracking System - Documentation

This project is a **GraphQL API** built with **Python**, **Graphene**, and **Neo4j** (Graph Database). It allows librarians to track books, patrons, borrowings, and automatically calculate fines.

---

## 🛠️ Technology Stack
- **Python**: The core programming language.
- **Graphene**: A code-first GraphQL framework.
- **FastAPI**: The web framework for our API server.
- **Neo4j**: Our Graph Database.
- **Uvicorn**: To run the FastAPI app.

---

## ⚙️ Environment Setup

### 1. Prerequisites
- Install **Python 3.8+**
- A **Neo4j Database**: Cloud instance (Neo4j Aura) or local.

### 2. Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
# Windows: venv\Scripts\activate
```

### 3. Database Configuration
Create a `.env` file in the root directory:
```env
NEO4J_URI=neo4j+ssc://bf9d0abe.databases.neo4j.io
NEO4J_USERNAME=bf9d0abe
NEO4J_PASSWORD=u7bhku2ivzlPR9DSjyyvtxxY_zDo2cMVTuWSXVCc68s
```

---

## 📜 File Structure: Who does what?

### Core Application
- **`app/schema.py`**: Defines all our Data Types (Books, Patrons, etc.) as Python classes using **Graphene**. It also contains the Database logic (resolvers).
- **`app/main.py`**: The entry point. It creates a **FastAPI** application and connects the Graphene schema to a web route.

### Utilities
- **`app/seed.py`**: Helper script to populate the graph database.
- **`requirements.txt`**: A specific list of dependencies provided for this environment.

---

## 🚀 Commands to Run

| Task | Command |
| :--- | :--- |
| **Install Libraries** | `pip install -r requirements.txt` |
| **Setup Sample Data** | `python -m app.seed` |
| **Start the Server** | `python -m app.main` |

---

## 🔍 Testing the API (Examples with Sample Data)

Once your server is running (`python -m app.main`), open **`http://localhost:8000`**. 

### 1. Get Available Books
**Scenario:** Check which books can be borrowed.
```graphql
query {
  availableBooks {
    title
    available
    author { name }
  }
}
```
**Expected (Seed Data):** Should show "Foundation" and "The Hobbit".

### 2. Get Overdue Books
**Scenario:** Find books that are past their due date.
```graphql
query {
  overdueBorrows {
    book { title }
    patron { name }
    dueDate
  }
}
```
**Expected (Seed Data):** Should show "Foundation" borrowed by "Chaitanya" (due date was Jan 2024).

### 3. Get Patron History
**Scenario:** See what a specific person has borrowed.
```graphql
query {
  patron(id: "1") {
    name
    borrows {
      book { title }
      borrowDate
      dueDate
      status
    }
  }
}
```

### 4. Borrow a Book
**Scenario:** "Navin" (ID: 2) wants to borrow "The Hobbit" (ID: 2).
```graphql
mutation {
  createBorrow(input: {
    bookId: "2",
    patronId: "2",
    dueDate: "2024-12-31"
  }) {
    borrow {
      id
      dueDate
      status
    }
  }
}
```

### 5. Return a Book & Calculate Fines
**Scenario:** "Chaitanya" returns the overdue "Foundation" book.
**Step A:** Get the Borrow ID from the Overdue query (it's `borrow-overdue-1`).
**Step B:** Run the mutation:
```graphql
mutation {
  returnBook(input: {
    borrowId: "borrow-overdue-1"
  }) {
    borrow {
      id
      returnDate
      status
    }
  }
}
```
**Result:** Check the Patron's `fines` list afterward to see the calculated late fee!

---

