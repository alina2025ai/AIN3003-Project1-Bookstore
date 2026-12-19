import os
from urllib.parse import quote_plus
from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)

# Configuration via Kubernetes ConfigMap / Secret / Environment Variables
MONGO_USERNAME = os.getenv("MONGO_USERNAME", "admin")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "admin")
MONGO_HOST = os.getenv("MONGO_HOST", "mongodb-service")
MONGO_PORT = os.getenv("MONGO_PORT", "27017")
MONGO_DB = os.getenv("MONGO_DB", "BOOKSTORE")
MONGO_AUTH_SOURCE = os.getenv("MONGO_AUTH_SOURCE", "admin")
COLLECTION_NAME = os.getenv("MONGO_COLLECTION", "books")

encoded_user = quote_plus(MONGO_USERNAME)
encoded_pass = quote_plus(MONGO_PASSWORD)
MONGO_URI = (
    f"mongodb://{encoded_user}:{encoded_pass}@"
    f"{MONGO_HOST}:{MONGO_PORT}/{MONGO_DB}?authSource={MONGO_AUTH_SOURCE}"
)

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB]
books_collection = db[COLLECTION_NAME]


def serialize_book(doc):
    return {
        "id": str(doc["_id"]),
        "title": doc.get("title"),
        "author": doc.get("author"),
        "price": doc.get("price"),
        "stock": doc.get("stock", 0),
    }


@app.get("/health")
def health_check():
    try:
        client.admin.command("ping")
        return jsonify({
            "status": "ok",
            "database": MONGO_DB,
            "mongo_host": MONGO_HOST,
        }), 200
    except PyMongoError as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 503


# CREATE
@app.post("/books")
def create_book():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    author = data.get("author")
    price = data.get("price")
    stock = data.get("stock", 0)

    if not title or not author or price is None:
        return jsonify({"error": "title, author, and price are required"}), 400

    doc = {
        "title": title,
        "author": author,
        "price": float(price),
        "stock": int(stock),
    }
    result = books_collection.insert_one(doc)
    doc["_id"] = result.inserted_id
    return jsonify(serialize_book(doc)), 201


# READ (All)
@app.get("/books")
def list_books():
    books = [serialize_book(doc) for doc in books_collection.find()]
    return jsonify({"count": len(books), "books": books}), 200


# READ (Single)
@app.get("/books/<book_id>")
def get_book(book_id):
    try:
        oid = ObjectId(book_id)
    except InvalidId:
        return jsonify({"error": "Invalid book ID"}), 400

    doc = books_collection.find_one({"_id": oid})
    if not doc:
        return jsonify({"error": "Book not found"}), 404
    return jsonify(serialize_book(doc)), 200


# UPDATE
@app.put("/books/<book_id>")
def update_book(book_id):
    try:
        oid = ObjectId(book_id)
    except InvalidId:
        return jsonify({"error": "Invalid book ID"}), 400

    data = request.get_json(silent=True) or {}
    update_fields = {}
    for field in ("title", "author", "price", "stock"):
        if field in data:
            if field == "price":
                update_fields[field] = float(data[field])
            elif field == "stock":
                update_fields[field] = int(data[field])
            else:
                update_fields[field] = data[field]

    if not update_fields:
        return jsonify({"error": "No valid fields provided for update"}), 400

    result = books_collection.update_one({"_id": oid}, {"$set": update_fields})
    if result.matched_count == 0:
        return jsonify({"error": "Book not found"}), 404

    updated = books_collection.find_one({"_id": oid})
    return jsonify(serialize_book(updated)), 200


# DELETE
@app.delete("/books/<book_id>")
def delete_book(book_id):
    try:
        oid = ObjectId(book_id)
    except InvalidId:
        return jsonify({"error": "Invalid book ID"}), 400

    result = books_collection.delete_one({"_id": oid})
    if result.deleted_count == 0:
        return jsonify({"error": "Book not found"}), 404

    return jsonify({"message": "Book deleted", "id": book_id}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
