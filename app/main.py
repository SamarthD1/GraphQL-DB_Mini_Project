from fastapi import FastAPI
from starlette_graphene import GraphQLApp
from .schema import schema
import uvicorn

app = FastAPI()

# Add GraphQL route using Starlette's GraphQLApp (compatible with FastAPI)
app.add_route("/", GraphQLApp(schema=schema))

if __name__ == "__main__":
    print("🚀 Librarian Graphene API ready at http://localhost:8000")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
