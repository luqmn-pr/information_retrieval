# 📚 Dokumentasi Sistem Information Retrieval TF-IDF

## Deskripsi Singkat

Sistem ini adalah **aplikasi web Information Retrieval berbasis TF-IDF** untuk dokumen **Bahasa Indonesia**. Sistem memungkinkan pengguna untuk:
- Mengunggah dokumen (PDF, Word, TXT)
- Melakukan pencarian berdasarkan query
- Melihat ranking dokumen berdasarkan **Cosine Similarity**

---

## 🏗️ Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (Web Browser)                       │
│  ┌──────────┐ ┌──────────────┐ ┌────────┐ ┌────────────┐       │
│  │Dashboard │ │Preprocessing │ │TF-IDF  │ │Similarity  │       │
│  └────┬─────┘ └──────┬───────┘ └───┬────┘ └─────┬──────┘       │
└───────┼──────────────┼─────────────┼────────────┼───────────────┘
        │              │             │            │
        ▼              ▼             ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                     BACKEND (Flask REST API)                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    TF-IDF Engine                         │   │
│  │  ┌──────────────┐  ┌─────────┐  ┌──────────────────┐   │   │
│  │  │Preprocessing │  │ TF-IDF  │  │ Cosine Similarity│   │   │
│  │  │   Module     │  │ Matrix  │  │    Calculator    │   │   │
│  │  └──────┬───────┘  └─────────┘  └──────────────────┘   │   │
│  │         │                                               │   │
│  │         ▼                                               │   │
│  │  ┌──────────────┐                                       │   │
│  │  │   Sastrawi   │ ◄── Indonesian NLP Library            │   │
│  │  │  (Stemmer)   │                                       │   │
│  │  └──────────────┘                                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    File Handlers                         │   │
│  │         (PDF, DOCX, TXT Reader & Writer)                 │   │
│  └─────────────────────────────────────────────────────────┘   │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     STORAGE (Dataset Folder)                    │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │  dataset/pdf │ │ dataset/doc  │ │ dataset/text │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📂 Konsep Load Document

### Struktur Folder Dataset

```
📁 dataset/
├── 📁 pdf/      # File PDF (.pdf)
├── 📁 doc/      # File Word (.docx, .doc)
└── 📁 text/     # File Text (.txt)
```

### Alur Loading

```
┌─────────────────────────────────────────────────────────────────┐
│                        SERVER STARTUP                           │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │ load_dataset_on_startup│
                    └───────────┬───────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  scan_dataset_folder  │
                    │ (pdf/, doc/, text/)   │
                    └───────────┬───────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │   Loop setiap file    │◄─────┐
                    └───────────┬───────────┘      │
                                │                  │
                                ▼                  │
                    ┌───────────────────────┐      │
                    │ extract_text_from_path│      │
                    └───────────┬───────────┘      │
                                │                  │
                                ▼                  │
                    ┌───────────────────────┐      │
                    │    preprocess()       │      │
                    │   (tokenisasi)        │      │
                    └───────────┬───────────┘      │
                                │                  │
                                ▼                  │
                    ┌───────────────────────┐      │
                    │  Simpan ke df_docs    │──────┘
                    └───────────┬───────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │  _calculate_tfidf()   │
                    │    (sekali saja)      │
                    └───────────┬───────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │     SERVER READY      │
                    └───────────────────────┘
```

### Tabel Aksi Loading

| Event | Aksi |
|-------|------|
| **Startup** | Scan semua folder → Load semua dokumen → Hitung TF-IDF sekali |
| **Upload** | Ekstrak teks → Simpan ke folder → Tambah ke engine → Recalculate TF-IDF |
| **Delete** | Hapus dari engine → Hapus file dari disk → Recalculate TF-IDF |

---

## 🔄 Alur Logic Pencarian

```
┌────────────────────────────────────────────────────────────────────────┐
│                         ALUR PENCARIAN                                 │
└────────────────────────────────────────────────────────────────────────┘

User                    Flask API               TFIDFEngine          Preprocessing
  │                         │                       │                     │
  │  POST /api/search       │                       │                     │
  │  {query: "belajar"}     │                       │                     │
  │────────────────────────>│                       │                     │
  │                         │                       │                     │
  │                         │     preprocess(query) │                     │
  │                         │──────────────────────────────────────────-->│
  │                         │                       │                     │
  │                         │     tokens: ["ajar"]  │                     │
  │                         │<────────────────────────────────────────────│
  │                         │                       │                     │
  │                         │    search(query)      │                     │
  │                         │──────────────────────>│                     │
  │                         │                       │                     │
  │                         │                       │ 1. Calculate Query  │
  │                         │                       │    TF-IDF Vector    │
  │                         │                       │                     │
  │                         │                       │ 2. Cosine Similarity│
  │                         │                       │    dengan semua     │
  │                         │                       │    dokumen          │
  │                         │                       │                     │
  │                         │                       │ 3. Sort by score    │
  │                         │   Ranked Results      │                     │
  │                         │<──────────────────────│                     │
  │                         │                       │                     │
  │   JSON Response         │                       │                     │
  │   {results: [...]}      │                       │                     │
  │<────────────────────────│                       │                     │
  │                         │                       │                     │
```

---

## ⚙️ Metode Preprocessing (NLP Pipeline)

Menggunakan library **Sastrawi** untuk Bahasa Indonesia.

### Pipeline Steps

```
┌──────────────┐    ┌──────────────┐    ┌────────────────┐    ┌──────────────┐    ┌────────────┐
│  Teks Asli   │───>│ Case Folding │───>│    Cleaning    │───>│   Stopword   │───>│  Stemming  │
│              │    │              │    │                │    │   Removal    │    │   (ECS)    │
└──────────────┘    └──────────────┘    └────────────────┘    └──────────────┘    └─────┬──────┘
                                                                                        │
                                                                                        ▼
                                                                              ┌────────────────┐
                                                                              │  Tokenisasi    │
                                                                              │  ["kata1",     │
                                                                              │   "kata2"]     │
                                                                              └────────────────┘
```

### Detail Setiap Step

| Step | Deskripsi | Input | Output |
|------|-----------|-------|--------|
| **Case Folding** | Ubah ke huruf kecil | `"Belajar PYTHON"` | `"belajar python"` |
| **Cleaning** | Hapus angka & tanda baca | `"belajar123!"` | `"belajar"` |
| **Stopword Removal** | Hapus kata umum (yang, dan, di, dll) | `"yang belajar di"` | `"belajar"` |
| **Stemming (ECS)** | Ubah ke kata dasar | `"pembelajaran"` | `"ajar"` |
| **Tokenisasi** | Pisah menjadi token/kata | `"ajar python"` | `["ajar", "python"]` |

### Algoritma Stemming: Enhanced Confix Stripping (ECS)

Sastrawi menggunakan algoritma **ECS** yang merupakan pengembangan dari Confix Stripping untuk Bahasa Indonesia:
- Menghapus prefix (me-, di-, ber-, ke-, pe-, ter-, se-)
- Menghapus suffix (-kan, -an, -i)
- Menangani aturan morfologi khusus Bahasa Indonesia

---

## 📊 Metode TF-IDF

### Rumus Matematika

```
┌─────────────────────────────────────────────────────────────┐
│                    TERM FREQUENCY (TF)                      │
│                                                             │
│   TF(t,d) = Jumlah kemunculan term t dalam dokumen d       │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│             INVERSE DOCUMENT FREQUENCY (IDF)                │
│                                                             │
│   IDF(t) = log₁₀(N / df(t))                                │
│                                                             │
│   dimana:                                                   │
│     N     = Total jumlah dokumen dalam corpus               │
│     df(t) = Jumlah dokumen yang mengandung term t          │
│                                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                        TF-IDF                               │
│                                                             │
│   TF-IDF(t,d) = TF(t,d) × IDF(t)                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Contoh Perhitungan TF-IDF

**Corpus:** 2 dokumen
- Doc1: "python python python belajar belajar"
- Doc2: "python web web"

| Term | Doc1 TF | Doc2 TF | DF | IDF (N=2) | Doc1 TF-IDF | Doc2 TF-IDF |
|------|---------|---------|-----|-----------|-------------|-------------|
| python | 3 | 1 | 2 | log(2/2) = 0 | 0 | 0 |
| belajar | 2 | 0 | 1 | log(2/1) = 0.301 | 0.602 | 0 |
| web | 0 | 2 | 1 | log(2/1) = 0.301 | 0 | 0.602 |

**Interpretasi:**
- Term "python" muncul di semua dokumen → IDF = 0 → tidak diskriminatif
- Term "belajar" hanya di Doc1 → IDF tinggi → diskriminatif untuk Doc1
- Term "web" hanya di Doc2 → IDF tinggi → diskriminatif untuk Doc2

---

## 🎯 Metode Cosine Similarity

Mengukur kemiripan antara Query Vector dan Document Vector berdasarkan sudut antar vektor.

### Rumus

```
┌─────────────────────────────────────────────────────────────┐
│                    COSINE SIMILARITY                        │
│                                                             │
│                         A · B                               │
│   Similarity(A,B) = ─────────────                          │
│                      ||A|| × ||B||                          │
│                                                             │
│   dimana:                                                   │
│     A · B   = Dot product dari vektor A dan B              │
│     ||A||   = Magnitude/norm dari vektor A                 │
│     ||B||   = Magnitude/norm dari vektor B                 │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Contoh Perhitungan

```
Query Vector:    [0.5, 0.3, 0.0]
Document Vector: [0.6, 0.2, 0.4]

Step 1: Dot Product
  A · B = (0.5 × 0.6) + (0.3 × 0.2) + (0.0 × 0.4)
        = 0.30 + 0.06 + 0.00
        = 0.36

Step 2: Magnitude Query
  ||A|| = √(0.5² + 0.3² + 0.0²)
        = √(0.25 + 0.09 + 0)
        = √0.34
        = 0.583

Step 3: Magnitude Document
  ||B|| = √(0.6² + 0.2² + 0.4²)
        = √(0.36 + 0.04 + 0.16)
        = √0.56
        = 0.748

Step 4: Final Similarity
  Similarity = 0.36 / (0.583 × 0.748)
             = 0.36 / 0.436
             = 0.826 (82.6% similar)
```

### Interpretasi Nilai

| Nilai | Interpretasi |
|-------|--------------|
| 0.0 | Tidak ada kemiripan sama sekali |
| 0.1 - 0.3 | Kemiripan rendah |
| 0.4 - 0.6 | Kemiripan sedang |
| 0.7 - 0.9 | Kemiripan tinggi |
| 1.0 | Identik / Sama persis |

---

## 🌐 API Endpoints

| Endpoint | Method | Fungsi | Request Body |
|----------|--------|--------|--------------|
| `/api/stats` | GET | Statistik corpus | - |
| `/api/documents` | GET | List semua dokumen | - |
| `/api/upload` | POST | Upload dokumen baru | `multipart/form-data` |
| `/api/documents/<filename>` | DELETE | Hapus dokumen | - |
| `/api/reset` | POST | Reset semua dokumen | - |
| `/api/search` | POST | Pencarian dengan query | `{"query": "..."}` |
| `/api/preprocessing/<filename>` | GET | Detail preprocessing | - |
| `/api/tfidf-matrix` | GET | Data matrix TF-IDF | - |
| `/api/similarity-detail` | POST | Detail perhitungan similarity | `{"query": "..."}` |

---

## 🗂️ Struktur File Project

```
📁 Project Root/
│
├── 📄 app.py                    # Flask main application
├── 📄 requirements.txt          # Python dependencies
├── 📄 README.md                 # Dokumentasi (file ini)
├── 📄 logic.ipynb               # Jupyter notebook untuk research
│
├── 📁 dataset/                  # Persistent document storage
│   ├── 📁 pdf/                  # File PDF
│   ├── 📁 doc/                  # File Word (DOCX, DOC)
│   └── 📁 text/                 # File Text (TXT)
│
├── 📁 utils/
│   ├── 📄 __init__.py
│   ├── 📄 preprocessing.py      # NLP preprocessing (Sastrawi)
│   ├── 📄 tfidf_engine.py       # TF-IDF calculation engine
│   └── 📄 file_handlers.py      # File I/O utilities
│
├── 📁 templates/
│   ├── 📄 base.html             # Base template (Tailwind CSS)
│   ├── 📄 dashboard.html        # Main dashboard
│   ├── 📄 preprocessing.html    # Preprocessing visualization
│   ├── 📄 tfidf.html            # TF-IDF matrix view
│   └── 📄 similarity.html       # Similarity results
│
└── 📁 static/
    ├── 📁 css/
    │   └── 📄 style.css
    └── 📁 js/
        └── 📄 dashboard.js
```

---

## 🚀 Cara Menjalankan

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Letakkan dokumen di folder dataset
#    - PDF ke dataset/pdf/
#    - Word ke dataset/doc/
#    - TXT ke dataset/text/

# 3. Jalankan server
python app.py

# 4. Buka browser
#    http://localhost:5000
```

---

## 📦 Dependencies

| Library | Versi | Fungsi |
|---------|-------|--------|
| Flask | 3.0.0 | Web framework |
| pandas | 2.1.4 | Data manipulation |
| numpy | 1.26.2 | Numerical computation |
| PyPDF2 | 3.0.1 | PDF text extraction |
| python-docx | 1.1.0 | Word document extraction |
| Sastrawi | 1.2.0 | Indonesian NLP (stemmer & stopwords) |
| Werkzeug | 3.0.1 | WSGI utilities |

---

## 📚 Referensi

1. **Sastrawi**: Library stemmer Bahasa Indonesia berbasis algoritma Enhanced Confix Stripping (ECS)
2. **TF-IDF**: Manning, Raghavan & Schütze (2008). Introduction to Information Retrieval
3. **Cosine Similarity**: Metode standar untuk mengukur kemiripan dokumen dalam Information Retrieval
4. **ECS Algorithm**: Asian, J., et al. (2005). A Flexible Combination of Morphological Functions for Effective Stemming in Bahasa Indonesia

---

## 👥 Tim Pengembang

**Tugas Akhir - Kelompok 3**
- NIM: 152023067
- Nama: Luqmanul Hakim
- Mata Kuliah: Data Mining
- Semester: 5
