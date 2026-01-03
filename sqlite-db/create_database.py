"""
Script tạo database với dữ liệu mẫu cho hệ thống quản lý kho thuốc
"""
import sqlite3
import pandas as pd
from pathlib import Path
import os

# Đường dẫn
BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
DB_PATH = DB_DIR / "drug-warehouse.db"
DATA_DIR = BASE_DIR / "data"

# Tạo thư mục nếu chưa có
DB_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

def init_db(conn: sqlite3.Connection):
    """Tạo các bảng trong database"""
    cur = conn.cursor()
    
    # Xóa các bảng cũ nếu có
    cur.execute("DROP TABLE IF EXISTS inventory")
    cur.execute("DROP TABLE IF EXISTS import_items")
    cur.execute("DROP TABLE IF EXISTS imports")
    cur.execute("DROP TABLE IF EXISTS medicines")
    cur.execute("DROP TABLE IF EXISTS suppliers")
    
    # Tạo bảng suppliers
    cur.execute("""CREATE TABLE suppliers (
                    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    contact TEXT,
                    address TEXT
                );""")
    
    # Tạo bảng medicines
    cur.execute("""CREATE TABLE medicines (
                    medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    unit TEXT
                );""")
    
    # Tạo bảng imports
    cur.execute("""CREATE TABLE imports (
                    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    import_date TEXT,
                    total_amount INTEGER,
                    supplier_id INTEGER,
                    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
                );""")
    
    # Tạo bảng import_items
    cur.execute("""CREATE TABLE import_items (
                    import_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    import_id INTEGER,
                    medicine_id INTEGER,
                    batch_code TEXT,
                    quantity INTEGER,
                    expiry_date TEXT,
                    import_price INTEGER,
                    FOREIGN KEY (import_id) REFERENCES imports(import_id),
                    FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id)
                );""")
    
    # Tạo bảng inventory
    cur.execute("""CREATE TABLE inventory (
                    inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    import_id INTEGER,
                    medicine_id INTEGER,
                    batch_code TEXT,
                    expired_date TEXT,
                    import_price INTEGER,
                    selling_price INTEGER,
                    quantity INTEGER,
                    FOREIGN KEY (import_id) REFERENCES imports(import_id),
                    FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id),
                    UNIQUE (medicine_id, batch_code)
                );""")
    
    conn.commit()
    print("✓ Đã tạo các bảng trong database")

def create_sample_data():
    """Tạo dữ liệu mẫu"""
    
    # Dữ liệu suppliers
    suppliers_data = {
        'name': [
            'Công ty Dược phẩm ABC',
            'Công ty Dược phẩm XYZ',
            'Công ty Dược phẩm DEF',
            'Công ty Dược phẩm GHI'
        ],
        'contact': [
            '0123456789',
            '0987654321',
            '0111222333',
            '0444555666'
        ],
        'address': [
            '123 Đường ABC, Quận 1, TP.HCM',
            '456 Đường XYZ, Quận 2, TP.HCM',
            '789 Đường DEF, Quận 3, TP.HCM',
            '321 Đường GHI, Quận 4, TP.HCM'
        ]
    }
    
    # Dữ liệu medicines
    medicines_data = {
        'name': [
            'Paracetamol 500mg',
            'Amoxicillin 500mg',
            'Ibuprofen 400mg',
            'Aspirin 100mg',
            'Ciprofloxacin 500mg',
            'Metformin 500mg',
            'Omeprazole 20mg',
            'Amlodipine 5mg',
            'Atorvastatin 20mg',
            'Metronidazole 500mg'
        ],
        'unit': [
            'Viên', 'Viên', 'Viên', 'Viên', 'Viên',
            'Viên', 'Viên', 'Viên', 'Viên', 'Viên'
        ]
    }
    
    # Tạo DataFrame và lưu CSV
    suppliers_df = pd.DataFrame(suppliers_data)
    medicines_df = pd.DataFrame(medicines_data)
    
    suppliers_df.to_csv(DATA_DIR / "suppliers.csv", index=False)
    medicines_df.to_csv(DATA_DIR / "medicines.csv", index=False)
    
    print("✓ Đã tạo file CSV cho suppliers và medicines")
    
    # Tạo dữ liệu imports
    imports_data = {
        'import_date': [
            '2024-01-15',
            '2024-02-20',
            '2024-03-10',
            '2024-04-05'
        ],
        'total_amount': [5000000, 7500000, 6000000, 8000000],
        'supplier_id': [1, 2, 1, 3]
    }
    imports_df = pd.DataFrame(imports_data)
    imports_df.to_csv(DATA_DIR / "imports.csv", index=False)
    
    # Tạo dữ liệu import_items
    import_items_data = {
        'import_id': [1, 1, 2, 2, 3, 3, 4, 4],
        'medicine_id': [1, 2, 3, 4, 5, 6, 7, 8],
        'batch_code': ['B001', 'B002', 'B003', 'B004', 'B005', 'B006', 'B007', 'B008'],
        'quantity': [1000, 500, 800, 600, 700, 900, 500, 400],
        'expiry_date': ['2025-12-31', '2025-11-30', '2025-10-31', '2025-09-30', 
                       '2025-08-31', '2025-07-31', '2025-06-30', '2025-05-31'],
        'import_price': [5000, 15000, 8000, 3000, 20000, 10000, 12000, 6000]
    }
    import_items_df = pd.DataFrame(import_items_data)
    import_items_df.to_csv(DATA_DIR / "import_items.csv", index=False)
    
    # Tạo dữ liệu inventory
    inventory_data = {
        'import_id': [1, 1, 2, 2, 3, 3, 4, 4],
        'medicine_id': [1, 2, 3, 4, 5, 6, 7, 8],
        'batch_code': ['B001', 'B002', 'B003', 'B004', 'B005', 'B006', 'B007', 'B008'],
        'expired_date': ['2025-12-31', '2025-11-30', '2025-10-31', '2025-09-30',
                        '2025-08-31', '2025-07-31', '2025-06-30', '2025-05-31'],
        'import_price': [5000, 15000, 8000, 3000, 20000, 10000, 12000, 6000],
        'selling_price': [8000, 25000, 12000, 5000, 35000, 15000, 20000, 10000],
        'quantity': [950, 480, 750, 580, 650, 850, 450, 380]  # Một số đã bán
    }
    inventory_df = pd.DataFrame(inventory_data)
    inventory_df.to_csv(DATA_DIR / "inventory.csv", index=False)
    
    print("✓ Đã tạo file CSV cho imports, import_items và inventory")
    
    return suppliers_df, medicines_df, imports_df, import_items_df, inventory_df

def import_data(conn: sqlite3.Connection):
    """Import dữ liệu từ CSV vào database"""
    
    # Tạo dữ liệu mẫu nếu chưa có
    if not (DATA_DIR / "suppliers.csv").exists():
        create_sample_data()
    
    # Import từ CSV
    suppliers_df = pd.read_csv(DATA_DIR / "suppliers.csv")
    medicines_df = pd.read_csv(DATA_DIR / "medicines.csv")
    imports_df = pd.read_csv(DATA_DIR / "imports.csv")
    import_items_df = pd.read_csv(DATA_DIR / "import_items.csv")
    inventory_df = pd.read_csv(DATA_DIR / "inventory.csv")
    
    suppliers_df.to_sql("suppliers", conn, if_exists="append", index=False)
    print(f"✓ Đã import {len(suppliers_df)} suppliers")
    
    medicines_df.to_sql("medicines", conn, if_exists="append", index=False)
    print(f"✓ Đã import {len(medicines_df)} medicines")
    
    imports_df.to_sql("imports", conn, if_exists="append", index=False)
    print(f"✓ Đã import {len(imports_df)} imports")
    
    import_items_df.to_sql("import_items", conn, if_exists="append", index=False)
    print(f"✓ Đã import {len(import_items_df)} import_items")
    
    inventory_df.to_sql("inventory", conn, if_exists="append", index=False)
    print(f"✓ Đã import {len(inventory_df)} inventory items")
    
    conn.commit()

def main():
    """Hàm chính"""
    print("=" * 60)
    print("TẠO DATABASE CHO HỆ THỐNG QUẢN LÝ KHO THUỐC")
    print("=" * 60)
    print()
    
    # Xóa database cũ nếu có
    if DB_PATH.exists():
        print(f"⚠ Đã tìm thấy database cũ tại: {DB_PATH}")
        response = input("Bạn có muốn xóa và tạo lại? (y/n): ")
        if response.lower() != 'y':
            print("Hủy bỏ.")
            return
        DB_PATH.unlink()
        print("✓ Đã xóa database cũ")
    
    # Tạo database mới
    print(f"\nĐang tạo database tại: {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))
    
    try:
        # Tạo schema
        init_db(conn)
        
        # Import dữ liệu
        print("\nĐang import dữ liệu...")
        import_data(conn)
        
        # Kiểm tra
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM medicines")
        medicine_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM inventory")
        inventory_count = cur.fetchone()[0]
        
        print()
        print("=" * 60)
        print("✓ HOÀN TẤT!")
        print("=" * 60)
        print(f"Database đã được tạo tại: {DB_PATH}")
        print(f"Tổng số thuốc: {medicine_count}")
        print(f"Tổng số item trong kho: {inventory_count}")
        print()
        print("Bạn có thể test bằng cách chạy:")
        print("  python test_router_pipeline.py")
        
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

if __name__ == "__main__":
    main()

