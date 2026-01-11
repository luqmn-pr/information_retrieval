// ============================================================================
// Global State
// ============================================================================
let currentQuery = "";

// ============================================================================
// DOM Elements
// ============================================================================
const elements = {
  // Stats
  statDocuments: document.getElementById("stat-documents"),
  statTokens: document.getElementById("stat-tokens"),
  statStatus: document.getElementById("stat-status"),

  // Search
  searchInput: document.getElementById("search-input"),
  btnSearch: document.getElementById("btn-search"),
  btnResetSearch: document.getElementById("btn-reset-search"),
  searchResults: document.getElementById("search-results"),
  resultsContainer: document.getElementById("results-container"),

  // Documents
  documentsTableBody: document.getElementById("documents-table-body"),
  noDocumentsRow: document.getElementById("no-documents-row"),
  btnResetAll: document.getElementById("btn-reset-all"),

  // Upload
  uploadArea: document.getElementById("upload-area"),
  fileInput: document.getElementById("file-input"),
  btnChooseFile: document.getElementById("btn-choose-file"),
  uploadProgress: document.getElementById("upload-progress"),
  uploadCount: document.getElementById("upload-count"),
  uploadBar: document.getElementById("upload-bar"),
};

// ============================================================================
// API Functions
// ============================================================================

async function fetchStats() {
  try {
    const response = await fetch("/api/stats");
    const data = await response.json();
    updateStats(data);
  } catch (error) {
    console.error("Error fetching stats:", error);
  }
}

async function fetchDocuments() {
  try {
    const response = await fetch("/api/documents");
    const documents = await response.json();
    renderDocuments(documents);
  } catch (error) {
    console.error("Error fetching documents:", error);
  }
}

async function uploadFiles(files) {
  const formData = new FormData();

  for (let file of files) {
    formData.append("files[]", file);
  }

  // Show progress
  elements.uploadProgress.classList.remove("hidden");
  elements.uploadCount.textContent = `0/${files.length}`;
  elements.uploadBar.style.width = "0%";

  try {
    const response = await fetch("/api/upload", {
      method: "POST",
      body: formData,
    });

    const result = await response.json();

    // Animate progress
    elements.uploadBar.style.width = "100%";
    elements.uploadCount.textContent = `${result.uploaded.length}/${files.length}`;

    // Show results
    if (result.uploaded.length > 0) {
      showNotification(
        `✅ ${result.uploaded.length} file berhasil diunggah`,
        "success"
      );

      // Refresh data
      await fetchStats();
      await fetchDocuments();
    }

    if (result.errors.length > 0) {
      showNotification(
        `⚠️ ${result.errors.length} file gagal: ${result.errors.join(", ")}`,
        "warning"
      );
    }

    // Hide progress after 2s
    setTimeout(() => {
      elements.uploadProgress.classList.add("hidden");
    }, 2000);
  } catch (error) {
    console.error("Upload error:", error);
    showNotification("❌ Error saat upload file", "error");
    elements.uploadProgress.classList.add("hidden");
  }
}

async function deleteDocument(filename) {
  if (!confirm(`Hapus dokumen "${filename}"?`)) {
    return;
  }

  try {
    const response = await fetch(
      `/api/documents/${encodeURIComponent(filename)}`,
      {
        method: "DELETE",
      }
    );

    const result = await response.json();

    if (result.success) {
      showNotification(`✅ ${filename} dihapus`, "success");
      await fetchStats();
      await fetchDocuments();
    }
  } catch (error) {
    console.error("Delete error:", error);
    showNotification("❌ Error saat menghapus dokumen", "error");
  }
}

async function resetAll() {
  if (
    !confirm(
      "Hapus SEMUA dokumen dari korpus? Tindakan ini tidak dapat dibatalkan."
    )
  ) {
    return;
  }

  try {
    const response = await fetch("/api/reset", {
      method: "POST",
    });

    const result = await response.json();

    if (result.success) {
      showNotification("✅ Semua dokumen dihapus", "success");
      await fetchStats();
      await fetchDocuments();

      // Clear search results
      elements.searchResults.classList.add("hidden");
      elements.searchInput.value = "";
    }
  } catch (error) {
    console.error("Reset error:", error);
    showNotification("❌ Error saat reset", "error");
  }
}

async function performSearch(query) {
  if (!query.trim()) {
    showNotification("⚠️ Masukkan query terlebih dahulu", "warning");
    return;
  }

  currentQuery = query;

  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ query: query }),
    });

    if (!response.ok) {
      const error = await response.json();
      showNotification(`⚠️ ${error.error}`, "warning");
      return;
    }

    const result = await response.json();

    // Store in sessionStorage for similarity page
    sessionStorage.setItem("lastSearchResults", JSON.stringify(result));

    // Show preview results
    renderSearchResults(result.results.slice(0, 5)); // Top 5
  } catch (error) {
    console.error("Search error:", error);
    showNotification("❌ Error saat pencarian", "error");
  }
}

// ============================================================================
// UI Update Functions
// ============================================================================

function updateStats(stats) {
  elements.statDocuments.textContent = stats.total_documents || 0;
  elements.statTokens.textContent = (stats.total_tokens || 0).toLocaleString(
    "id-ID"
  );

  if (stats.total_documents > 0) {
    elements.statStatus.textContent = "Siap";
    elements.statStatus.classList.add("text-green-600");
  } else {
    elements.statStatus.textContent = "Kosong";
    elements.statStatus.classList.remove("text-green-600");
  }
}

function renderDocuments(documents) {
  if (!documents || documents.length === 0) {
    elements.noDocumentsRow.classList.remove("hidden");
    // Clear other rows
    const rows = elements.documentsTableBody.querySelectorAll(
      "tr:not(#no-documents-row)"
    );
    rows.forEach((row) => row.remove());
    return;
  }

  elements.noDocumentsRow.classList.add("hidden");

  // Clear existing rows
  const rows = elements.documentsTableBody.querySelectorAll(
    "tr:not(#no-documents-row)"
  );
  rows.forEach((row) => row.remove());

  // Add document rows
  documents.forEach((doc) => {
    const row = document.createElement("tr");
    row.className = "hover:bg-background-light transition-colors";

    row.innerHTML = `
            <td class="px-6 py-4">
                <div class="flex items-center gap-3">
                    <div class="material-symbols-outlined ${getFileIconClass(
                      doc.filename
                    )}">
                        ${getFileIcon(doc.filename)}
                    </div>
                    <span class="font-medium">${doc.filename}</span>
                </div>
            </td>
            <td class="px-6 py-4 text-text-secondary">${doc.size}</td>
            <td class="px-6 py-4">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    ${doc.status === "indexed" ? "Terindeks" : doc.status}
                </span>
            </td>
            <td class="px-6 py-4 text-right">
                <button 
                    onclick="deleteDocument('${doc.filename}')" 
                    class="text-text-secondary hover:text-red-600 transition-colors"
                    title="Hapus dokumen"
                >
                    <span class="material-symbols-outlined text-lg">delete</span>
                </button>
            </td>
        `;

    elements.documentsTableBody.appendChild(row);
  });
}

function renderSearchResults(results) {
  if (!results || results.length === 0) {
    elements.searchResults.classList.add("hidden");
    return;
  }

  elements.searchResults.classList.remove("hidden");
  elements.resultsContainer.innerHTML = "";

  results.forEach((result, index) => {
    const div = document.createElement("div");
    div.className =
      "flex items-center justify-between p-3 bg-background-light rounded-lg hover:bg-blue-50 transition-colors";

    const similarityPercent = (result.similarity * 100).toFixed(1);
    const barColor =
      result.similarity > 0.5
        ? "bg-green-500"
        : result.similarity > 0.2
        ? "bg-blue-500"
        : "bg-gray-400";

    div.innerHTML = `
            <div class="flex items-center gap-3 flex-1">
                <span class="text-lg font-bold text-text-secondary">${
                  index + 1
                }</span>
                <span class="text-sm font-medium truncate">${
                  result.filename
                }</span>
            </div>
            <div class="flex items-center gap-3">
                <div class="w-24 bg-gray-200 rounded-full h-2">
                    <div class="${barColor} h-2 rounded-full transition-all" style="width: ${similarityPercent}%"></div>
                </div>
                <span class="text-sm font-bold text-primary min-w-[3rem] text-right">${similarityPercent}%</span>
            </div>
        `;

    elements.resultsContainer.appendChild(div);
  });
}

function getFileIcon(filename) {
  const ext = filename.split(".").pop().toLowerCase();
  if (ext === "pdf") return "picture_as_pdf";
  if (ext === "docx" || ext === "doc") return "description";
  return "text_snippet";
}

function getFileIconClass(filename) {
  const ext = filename.split(".").pop().toLowerCase();
  if (ext === "pdf") return "text-red-500";
  if (ext === "docx" || ext === "doc") return "text-blue-500";
  return "text-gray-500";
}

function showNotification(message, type = "info") {
  // Create notification element
  const notification = document.createElement("div");
  notification.className = `fixed top-20 right-4 z-50 px-6 py-3 rounded-lg shadow-lg text-white font-medium animate-slide-in ${
    type === "success"
      ? "bg-green-500"
      : type === "error"
      ? "bg-red-500"
      : type === "warning"
      ? "bg-yellow-500"
      : "bg-blue-500"
  }`;
  notification.textContent = message;

  document.body.appendChild(notification);

  // Remove after 3s
  setTimeout(() => {
    notification.remove();
  }, 3000);
}

// ============================================================================
// Event Listeners
// ============================================================================

// Search
elements.btnSearch.addEventListener("click", () => {
  performSearch(elements.searchInput.value);
});

elements.searchInput.addEventListener("keypress", (e) => {
  if (e.key === "Enter") {
    performSearch(elements.searchInput.value);
  }
});

elements.btnResetSearch.addEventListener("click", () => {
  elements.searchInput.value = "";
  elements.searchResults.classList.add("hidden");
  currentQuery = "";
});

// Suggestion pills
document.querySelectorAll(".suggestion-pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    elements.searchInput.value = pill.textContent;
    performSearch(pill.textContent);
  });
});

// Upload
elements.btnChooseFile.addEventListener("click", () => {
  elements.fileInput.click();
});

elements.fileInput.addEventListener("change", (e) => {
  const files = Array.from(e.target.files);
  if (files.length > 0) {
    uploadFiles(files);
  }
  // Reset input
  e.target.value = "";
});

// Drag & Drop
elements.uploadArea.addEventListener("dragover", (e) => {
  e.preventDefault();
  elements.uploadArea.classList.add("border-primary", "bg-blue-50");
});

elements.uploadArea.addEventListener("dragleave", () => {
  elements.uploadArea.classList.remove("border-primary", "bg-blue-50");
});

elements.uploadArea.addEventListener("drop", (e) => {
  e.preventDefault();
  elements.uploadArea.classList.remove("border-primary", "bg-blue-50");

  const files = Array.from(e.dataTransfer.files);
  if (files.length > 0) {
    uploadFiles(files);
  }
});

// Reset All
elements.btnResetAll.addEventListener("click", resetAll);

// ============================================================================
// Initialize
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  fetchStats();
  fetchDocuments();

  // Refresh stats every 5 seconds (optional)
  // setInterval(fetchStats, 5000);
});

// ============================================================================
// Expose functions globally for inline onclick handlers
// ============================================================================
window.deleteDocument = deleteDocument;
