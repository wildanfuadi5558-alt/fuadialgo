# app.py
"""
Aplikasi Web: Manajemen Data Mahasiswa (Lengkap)
- CRUD via web (Flask)
- File I/O (JSON)
- OOP: Person, Mahasiswa; DataManager (base) & FileDataManager (subclass)
- Searching: Linear, Binary, Sequential (recursive) -- via strategy classes (polymorphism)
- Sorting: Bubble, Insertion, Merge, Selection
- Regex validation
- Exception handling (ValidationError)
- Time Complexity comments included
- Guidelines: variable names jelas, modular functions, docstrings/comments
Language: Bahasa Indonesia
"""

from flask import Flask, request, render_template_string, redirect, url_for, flash
import json, re, os
from typing import List, Optional, Callable, Any

app = Flask(__name__)
app.secret_key = "super-secret-key"
DATA_FILE = "data.json"

# -------------------------
# Exceptions
# -------------------------
class ValidationError(Exception):
    """Raised when input validation gagal."""
    pass

# -------------------------
# OOP: Model
# -------------------------
class Person:
    """Base class untuk manusia (simple)."""
    def __init__(self, nama: str):
        self._nama = nama  # enkapsulasi (protected-ish)

    @property
    def nama(self) -> str:
        return self._nama

    @nama.setter
    def nama(self, value: str):
        self._nama = value

class Mahasiswa(Person):
    """Subclass Person yang merepresentasikan entitas Mahasiswa."""
    def __init__(self, nim: str, nama: str, kelas: str, jurusan: str, ipk: float):
        super().__init__(nama)
        self._nim = nim
        self._kelas = kelas
        self._jurusan = jurusan
        self._ipk = float(ipk)

    # enkapsulasi: gunakan properties
    @property
    def nim(self) -> str:
        return self._nim

    @property
    def kelas(self) -> str:
        return self._kelas

    @kelas.setter
    def kelas(self, value: str):
        self._kelas = value

    @property
    def jurusan(self) -> str:
        return self._jurusan

    @jurusan.setter
    def jurusan(self, value: str):
        self._jurusan = value

    @property
    def ipk(self) -> float:
        return self._ipk

    @ipk.setter
    def ipk(self, value: float):
        self._ipk = float(value)

    def to_dict(self) -> dict:
        return {
            "nim": self.nim,
            "nama": self.nama,
            "kelas": self.kelas,
            "jurusan": self.jurusan,
            "ipk": self.ipk
        }

    @classmethod
    def from_dict(cls, d: dict):
        return cls(d["nim"], d["nama"], d["kelas"], d["jurusan"], d["ipk"])

# -------------------------
# OOP: Data Manager (persistence)
# -------------------------
class DataManager:
    """Base data manager - interface dasar (bisa diperluas ke DB)"""
    def load(self) -> List[dict]:
        raise NotImplementedError

    def save(self, data: List[dict]) -> None:
        raise NotImplementedError

class FileDataManager(DataManager):
    """Implementasi DataManager yang menyimpan ke JSON file."""
    def __init__(self, filename: str):
        self._filename = filename

    def load(self) -> List[dict]:
        if not os.path.exists(self._filename):
            return []
        try:
            with open(self._filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return []
        except Exception:
            # jika file corrupt, kembalikan list kosong (aman)
            return []

    def save(self, data: List[dict]) -> None:
        with open(self._filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

# instance data manager (enkapsulasi penggunaan file)
data_manager = FileDataManager(DATA_FILE)

# -------------------------
# Validation (Regex)
# -------------------------
NIM_RE = re.compile(r"^[0-9]{8,12}$")
NAMA_RE = re.compile(r"^[A-Za-z ]+$")
KELAS_RE = re.compile(r"^[A-Za-z0-9\- ]+$")  # contoh: TI-1A
# jurusan minimal panjang 2
# ipk akan di-cast ke float

def validate_input(nim: str, nama: str, kelas: str, jurusan: str, ipk: Any) -> None:
    """Validasi input; raise ValidationError saat invalid."""
    if not NIM_RE.match(str(nim)):
        raise ValidationError("NIM harus 8-12 digit angka.")
    if not NAMA_RE.match(nama):
        raise ValidationError("Nama hanya boleh huruf dan spasi.")
    if not KELAS_RE.match(kelas):
        raise ValidationError("Kelas tidak valid.")
    if not isinstance(jurusan, str) or len(jurusan.strip()) < 2:
        raise ValidationError("Jurusan minimal 2 karakter.")
    try:
        v = float(ipk)
    except Exception:
        raise ValidationError("IPK harus angka (contoh: 3.75).")
    if not (0.0 <= v <= 4.0):
        raise ValidationError("IPK harus antara 0.00 dan 4.00.")

# -------------------------
# Searching strategies (polymorphism)
# -------------------------
class SearchStrategy:
    """Interface untuk strategi pencarian."""
    def search(self, data: List[dict], key: str, key_getter: Callable[[dict], Any]) -> Optional[tuple]:
        raise NotImplementedError

class LinearSearchStrategy(SearchStrategy):
    """Linear Search - O(n)"""
    def search(self, data, key, key_getter):
        for i, item in enumerate(data):
            if str(key_getter(item)) == str(key):
                return (i, item)
        return None

class BinarySearchStrategy(SearchStrategy):
    """Binary Search - O(log n). Data harus sudah terurut berdasarkan key_getter."""
    def search(self, data, key, key_getter):
        lo, hi = 0, len(data) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            mid_val = key_getter(data[mid])
            if str(mid_val) == str(key):
                return (mid, data[mid])
            elif str(mid_val) < str(key):
                lo = mid + 1
            else:
                hi = mid - 1
        return None

class SequentialSearchStrategy(SearchStrategy):
    """Sequential (rekursif) - O(n)"""
    def _rec(self, data, key, key_getter, i):
        if i >= len(data):
            return None
        if str(key_getter(data[i])) == str(key):
            return (i, data[i])
        return self._rec(data, key, key_getter, i+1)

    def search(self, data, key, key_getter):
        return self._rec(data, key, key_getter, 0)

# -------------------------
# Sorting algorithms
# -------------------------
def bubble_sort_inplace(arr: List[dict], key_getter: Callable[[dict], Any]) -> List[dict]:
    """
    Bubble Sort in-place.
    Time complexity: O(n^2) worst-case.
    """
    a = arr[:]  # copy untuk tidak merusak input reference
    n = len(a)
    for i in range(n):
        swapped = False
        for j in range(0, n-i-1):
            if str(key_getter(a[j])) > str(key_getter(a[j+1])):
                a[j], a[j+1] = a[j+1], a[j]
                swapped = True
        if not swapped:
            break
    return a

def insertion_sort(arr: List[dict], key_getter: Callable[[dict], Any]) -> List[dict]:
    """
    Insertion Sort.
    Time complexity: O(n^2) worst-case; O(n) best-case (sudah terurut).
    """
    a = arr[:]
    for i in range(1, len(a)):
        key_item = a[i]
        j = i - 1
        while j >= 0 and str(key_getter(a[j])) > str(key_getter(key_item)):
            a[j+1] = a[j]
            j -= 1
        a[j+1] = key_item
    return a

def selection_sort(arr: List[dict], key_getter: Callable[[dict], Any]) -> List[dict]:
    """
    Selection Sort.
    Time complexity: O(n^2)
    """
    a = arr[:]
    n = len(a)
    for i in range(n):
        min_idx = i
        for j in range(i+1, n):
            if str(key_getter(a[j])) < str(key_getter(a[min_idx])):
                min_idx = j
        a[i], a[min_idx] = a[min_idx], a[i]
    return a

def merge_sort(arr: List[dict], key_getter: Callable[[dict], Any]) -> List[dict]:
    """
    Merge Sort (stable).
    Time complexity: O(n log n)
    """
    if len(arr) <= 1:
        return arr[:]
    mid = len(arr)//2
    left = merge_sort(arr[:mid], key_getter)
    right = merge_sort(arr[mid:], key_getter)
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if str(key_getter(left[i])) <= str(key_getter(right[j])):
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged.extend(left[i:]); merged.extend(right[j:])
    return merged

# -------------------------
# Utility helpers
# -------------------------
def get_all_students() -> List[dict]:
    return data_manager.load()

def save_all_students(data: List[dict]) -> None:
    data_manager.save(data)

# -------------------------
# Web templates (Bootstrap)
# -------------------------
BASE_HEAD = """
<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Manajemen Data Mahasiswa</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<div class="container py-4">
"""

BASE_FOOT = """
</div>
</body>
</html>
"""

FLASH_BLOCK = """
{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    {% for cat, msg in messages %}
      <div class="alert alert-{{ 'success' if cat=='success' else 'danger' }} alert-dismissible fade show" role="alert">
        {{ msg }}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
      </div>
    {% endfor %}
  {% endif %}
{% endwith %}
"""

# -------------------------
# Routes: CRUD + Search + Sort
# -------------------------
@app.route("/")
def index():
    data = get_all_students()
    # default sort by nim (stable)
    data_sorted = merge_sort(data, lambda x: x.get("nim",""))
    html = BASE_HEAD + """
      <h1 class="mb-4">📘 Manajemen Data Mahasiswa</h1>
      """ + FLASH_BLOCK + """
      <div class="d-flex justify-content-between mb-3">
        <div>
          <a href="{{ url_for('add') }}" class="btn btn-primary">+ Tambah Mahasiswa</a>
        </div>
        <div>
          <form method="POST" action="{{ url_for('search') }}" class="d-flex g-2">
            <input name="key" class="form-control me-2" placeholder="Cari NIM atau Nama..." />
            <select name="search_method" class="form-select me-2" style="width:180px">
              <option value="linear">Linear</option>
              <option value="binary">Binary (harus urut)</option>
              <option value="sequential">Sequential (rekursif)</option>
            </select>
            <button class="btn btn-dark">Cari</button>
          </form>
        </div>
      </div>

      <div class="card mb-3">
        <div class="card-body">
          <form method="POST" action="{{ url_for('sort') }}" class="row g-2 align-items-center">
            <div class="col-auto">Urutkan berdasarkan:</div>
            <div class="col-auto">
              <select name="sort_key" class="form-select">
                <option value="nim">NIM</option>
                <option value="nama">Nama</option>
                <option value="ipk">IPK</option>
              </select>
            </div>
            <div class="col-auto">
              <select name="sort_method" class="form-select">
                <option value="merge">Merge (O(n log n))</option>
                <option value="insertion">Insertion (O(n^2))</option>
                <option value="bubble">Bubble (O(n^2))</option>
                <option value="selection">Selection (O(n^2))</option>
              </select>
            </div>
            <div class="col-auto">
              <button class="btn btn-secondary">Urutkan</button>
            </div>
          </form>
        </div>
      </div>

      <div class="table-responsive">
        <table class="table table-bordered table-striped bg-white">
          <thead class="table-dark">
            <tr><th>NIM</th><th>Nama</th><th>Kelas</th><th>Jurusan</th><th>IPK</th><th>Aksi</th></tr>
          </thead>
          <tbody>
          {% for m in data %}
            <tr>
              <td>{{ m['nim'] }}</td>
              <td>{{ m['nama'] }}</td>
              <td>{{ m['kelas'] }}</td>
              <td>{{ m['jurusan'] }}</td>
              <td>{{ m['ipk'] }}</td>
              <td>
                <a href="{{ url_for('edit', nim=m['nim']) }}" class="btn btn-warning btn-sm">Edit</a>
                <a href="{{ url_for('delete', nim=m['nim']) }}" class="btn btn-danger btn-sm" onclick="return confirm('Hapus data {{ m[\"nama\"] }}?')">Hapus</a>
              </td>
            </tr>
          {% endfor %}
          </tbody>
        </table>
      </div>
    """ + BASE_FOOT
    return render_template_string(html, data=data_sorted)

@app.route("/add", methods=["GET","POST"])
def add():
    if request.method == "POST":
        nim = request.form.get("nim","").strip()
        nama = request.form.get("nama","").strip()
        kelas = request.form.get("kelas","").strip()
        jurusan = request.form.get("jurusan","").strip()
        ipk = request.form.get("ipk","").strip()

        try:
            # Validasi
            validate_input(nim, nama, kelas, jurusan, ipk)

            # cek duplikat
            data = get_all_students()
            if any(str(x.get("nim")) == str(nim) for x in data):
                flash("NIM sudah terdaftar.", "error")
                return redirect(url_for("add"))

            m = Mahasiswa(nim, nama, kelas, jurusan, float(ipk))
            data.append(m.to_dict())
            save_all_students(data)
            flash("Mahasiswa berhasil ditambahkan.", "success")
            return redirect(url_for("index"))
        except ValidationError as ve:
            flash(str(ve), "error")
            return redirect(url_for("add"))
        except Exception as e:
            flash(f"Terjadi kesalahan: {e}", "error")
            return redirect(url_for("add"))

    html = BASE_HEAD + """
      <h2>Tambah Mahasiswa</h2>
      """ + FLASH_BLOCK + """
      <div class="card p-3">
        <form method="POST">
          <div class="mb-2">
            <label class="form-label">NIM</label>
            <input name="nim" class="form-control" placeholder="Contoh: 20230001">
          </div>
          <div class="mb-2">
            <label class="form-label">Nama</label>
            <input name="nama" class="form-control">
          </div>
          <div class="mb-2">
            <label class="form-label">Kelas</label>
            <input name="kelas" class="form-control" placeholder="Contoh: TI-1A">
          </div>
          <div class="mb-2">
            <label class="form-label">Jurusan</label>
            <input name="jurusan" class="form-control" placeholder="Contoh: Teknik Informatika">
          </div>
          <div class="mb-2">
            <label class="form-label">IPK</label>
            <input name="ipk" class="form-control" placeholder="Contoh: 3.75">
          </div>
          <div class="mt-3">
            <button class="btn btn-primary">Simpan</button>
            <a href="{{ url_for('index') }}" class="btn btn-secondary">Batal</a>
          </div>
        </form>
      </div>
    """ + BASE_FOOT
    return render_template_string(html)

@app.route("/edit/<nim>", methods=["GET","POST"])
def edit(nim):
    data = get_all_students()
    target = linear_search_in_list(data, nim)
    if target is None:
        flash("Data mahasiswa tidak ditemukan.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        nama = request.form.get("nama","").strip()
        kelas = request.form.get("kelas","").strip()
        jurusan = request.form.get("jurusan","").strip()
        ipk = request.form.get("ipk","").strip()
        try:
            validate_input(nim, nama, kelas, jurusan, ipk)
            # update fields
            target["nama"] = nama
            target["kelas"] = kelas
            target["jurusan"] = jurusan
            target["ipk"] = float(ipk)
            save_all_students(data)
            flash("Data berhasil diupdate.", "success")
            return redirect(url_for("index"))
        except ValidationError as ve:
            flash(str(ve), "error")
            return redirect(url_for("edit", nim=nim))
        except Exception as e:
            flash(f"Terjadi kesalahan: {e}", "error")
            return redirect(url_for("edit", nim=nim))

    html = BASE_HEAD + """
      <h2>Edit Mahasiswa</h2>
      """ + FLASH_BLOCK + """
      <div class="card p-3">
        <form method="POST">
          <div class="mb-2">
            <label class="form-label">NIM (tidak bisa diubah)</label>
            <input class="form-control" value="{{ m['nim'] }}" disabled>
          </div>
          <div class="mb-2">
            <label class="form-label">Nama</label>
            <input name="nama" class="form-control" value="{{ m['nama'] }}">
          </div>
          <div class="mb-2">
            <label class="form-label">Kelas</label>
            <input name="kelas" class="form-control" value="{{ m['kelas'] }}">
          </div>
          <div class="mb-2">
            <label class="form-label">Jurusan</label>
            <input name="jurusan" class="form-control" value="{{ m['jurusan'] }}">
          </div>
          <div class="mb-2">
            <label class="form-label">IPK</label>
            <input name="ipk" class="form-control" value="{{ m['ipk'] }}">
          </div>
          <div class="mt-3">
            <button class="btn btn-warning">Update</button>
            <a href="{{ url_for('index') }}" class="btn btn-secondary">Batal</a>
          </div>
        </form>
      </div>
    """ + BASE_FOOT
    return render_template_string(html, m=target)

@app.route("/delete/<nim>")
def delete(nim):
    data = get_all_students()
    target = linear_search_in_list(data, nim)
    if target is None:
        flash("Data tidak ditemukan.", "error")
    else:
        data.remove(target)
        save_all_students(data)
        flash("Data berhasil dihapus.", "success")
    return redirect(url_for("index"))

# -------------------------
# Search & Sort routes
# -------------------------
def linear_search_in_list(data: List[dict], key: str) -> Optional[dict]:
    """Helper yang mengembalikan dict item (bukan index)."""
    for item in data:
        if str(item.get("nim")) == str(key):
            return item
    return None

@app.route("/search", methods=["POST"])
def search():
    key = request.form.get("key","").strip()
    method = request.form.get("search_method","linear")
    data = get_all_students()
    # pilih strategi
    strategies = {
        "linear": LinearSearchStrategy(),
        "binary": BinarySearchStrategy(),
        "sequential": SequentialSearchStrategy()
    }
    strat: SearchStrategy = strategies.get(method, LinearSearchStrategy())
    # For binary search, ensure data sorted by nim
    if method == "binary":
        data_sorted = merge_sort(data, lambda x: x.get("nim",""))
    else:
        data_sorted = data
    res = strat.search(data_sorted, key, lambda x: x.get("nim",""))
    # jika tidak ditemukan oleh nim, coba cari by nama (contains)
    result_item = None
    if res:
        result_item = res[1]
    else:
        kl = key.lower()
        for it in data_sorted:
            if kl in str(it.get("nama","")).lower():
                result_item = it
                break

    html = BASE_HEAD + "<h2>Hasil Pencarian</h2>" + FLASH_BLOCK + """
      <div class="card p-3">
      {% if result %}
        <p><strong>NIM:</strong> {{ result['nim'] }}</p>
        <p><strong>Nama:</strong> {{ result['nama'] }}</p>
        <p><strong>Kelas:</strong> {{ result['kelas'] }}</p>
        <p><strong>Jurusan:</strong> {{ result['jurusan'] }}</p>
        <p><strong>IPK:</strong> {{ result['ipk'] }}</p>
      {% else %}
        <p class="text-danger">Data tidak ditemukan.</p>
      {% endif %}
      <a href="{{ url_for('index') }}" class="btn btn-dark mt-2">Kembali</a>
      </div>
    """ + BASE_FOOT
    return render_template_string(html, result=result_item)

@app.route("/sort", methods=["POST"])
def sort():
    sort_key = request.form.get("sort_key","nim")
    sort_method = request.form.get("sort_method","merge")
    data = get_all_students()
    key_getter = lambda x: x.get(sort_key,"")
    # pilih algorithm
    if sort_method == "bubble":
        sorted_data = bubble_sort_inplace(data, key_getter)
    elif sort_method == "insertion":
        sorted_data = insertion_sort(data, key_getter)
    elif sort_method == "selection":
        sorted_data = selection_sort(data, key_getter)
    else:
        sorted_data = merge_sort(data, key_getter)
    save_all_students(sorted_data)
    flash(f"Data diurutkan dengan {sort_method} berdasarkan {sort_key}.", "success")
    return redirect(url_for("index"))

# -------------------------
# Run app
# -------------------------
if __name__ == "__main__":
    # Pastikan file kosong tersedia
    if not os.path.exists(DATA_FILE):
        save_all_students([])
    app.run(debug=True)
