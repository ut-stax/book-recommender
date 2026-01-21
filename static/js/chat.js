const searchInput = document.getElementById("search-input");
const searchBtn = document.getElementById("search-btn");
const loadingEl = document.getElementById("loading");
const resultsSection = document.getElementById("results-section");
const booksGrid = document.getElementById("books-grid");
const emptyState = document.getElementById("empty-state");
const resultsQuery = document.getElementById("results-query");

/**
 * Create a book card element
 */
function createBookCard(book) {
    // Extract match percentage (0-100)
    const matchScore = book.match_percent || book.similarity_score || 0;
    let scoreClass = "high";
    
    if (matchScore < 60) scoreClass = "low";
    else if (matchScore < 80) scoreClass = "medium";
    
    const card = document.createElement("div");
    card.className = "book-card";
    
    // Use normalized field names
    const title = escapeHtml(book.title || "Untitled");
    const author = escapeHtml(book.author || "Unknown Author");
    const category = escapeHtml(book.category || "General");
    const description = escapeHtml((book.description || "").substring(0, 200).trim());
    const rating = book.rating || "N/A";
    
    card.innerHTML = `
        <div class="match-score ${scoreClass}">
            <span>${matchScore}%</span>
        </div>
        <h3 class="book-title">${title}</h3>
        <p class="book-author">by ${author}</p>
        <span class="book-category">${category}</span>
        <p class="book-description">${description || "No description available"}</p>
        <p class="book-rating">
            Rating: <span>${rating}</span>
        </p>
        <div class="card-actions">
            <button class="btn-secondary">View Details</button>
        </div>
    `;
    
    return card;
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    if (!text) return "";
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Display books in grid
 */
function displayBooks(books, query) {
    booksGrid.innerHTML = "";
    
    if (!books || books.length === 0) {
        resultsSection.style.display = "none";
        emptyState.style.display = "block";
        return;
    }
    
    resultsSection.style.display = "block";
    emptyState.style.display = "none";
    resultsQuery.textContent = `for "${escapeHtml(query)}"`;
    
    books.forEach(book => {
        const card = createBookCard(book);
        booksGrid.appendChild(card);
    });
}

/**
 * Perform search
 */
async function performSearch() {
    const query = searchInput.value.trim();
    
    if (!query) {
        alert("Please enter a search query");
        return;
    }
    
    // Show loading state
    loadingEl.style.display = "block";
    resultsSection.style.display = "none";
    emptyState.style.display = "none";
    booksGrid.innerHTML = "";
    
    try {
        console.log("Searching for:", query);
        
        const response = await fetch("/recommend", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ query })
        });
        
        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }
        
        const data = await response.json();
        console.log("Response received:", data);
        
        // Check if response has books array
        if (!data.books) {
            console.error("No books array in response!");
            emptyState.style.display = "block";
            resultsSection.style.display = "none";
            return;
        }
        
        // Always display results section (even if empty)
        if (data.books.length === 0) {
            console.warn("No books returned from search");
            emptyState.style.display = "block";
            resultsSection.style.display = "none";
        } else {
            console.log("Displaying", data.books.length, "books");
            displayBooks(data.books, query);
        }
        
    } catch (error) {
        console.error("Search error:", error);
        emptyState.style.display = "block";
        resultsSection.style.display = "none";
    } finally {
        loadingEl.style.display = "none";
    }
}

// Event listeners
searchBtn.addEventListener("click", performSearch);
searchInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") {
        performSearch();
    }
});
