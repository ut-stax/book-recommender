from flask import Flask, render_template, request, jsonify
from rag import retrieve_similar_books
from llm import generate_answer

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/recommend", methods=["POST"])
def recommend():
    """
    Recommend books based on user query.
    ALWAYS returns structured book data with match percentages.
    Never returns "No books found" - always shows books even with weak matches.
    """
    data = request.get_json()

    if not data or "query" not in data:
        return jsonify({"error": "No query provided"}), 400

    user_query = data["query"].strip()

    if not user_query:
        return jsonify({"error": "Query cannot be empty"})

    try:
        # 1️⃣ Retrieve similar books with scores from vector DB
        books = retrieve_similar_books(user_query, top_k=6)

        # 2️⃣ ALWAYS return books (even if empty list, frontend handles it)
        # NEVER return "No books found" - that's a UI responsibility
        return jsonify({
            "success": True,
            "books": books,
            "query": user_query,
            "count": len(books)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Server error: {str(e)}",
            "books": []
        }), 500


if __name__ == "__main__":
    app.run(debug=True)

