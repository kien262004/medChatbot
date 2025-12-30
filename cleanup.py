"""
Script để dọn dẹp các file và thư mục không cần thiết trước khi push lên git
"""
import os
import shutil
from pathlib import Path

def remove_directory(path):
    """Xóa thư mục và nội dung bên trong."""
    if os.path.exists(path):
        try:
            shutil.rmtree(path)
            print(f"✅ Đã xóa: {path}")
            return True
        except Exception as e:
            print(f"❌ Không thể xóa {path}: {e}")
            return False
    return False

def remove_file(path):
    """Xóa file."""
    if os.path.exists(path):
        try:
            os.remove(path)
            print(f"✅ Đã xóa: {path}")
            return True
        except Exception as e:
            print(f"❌ Không thể xóa {path}: {e}")
            return False
    return False

def cleanup():
    """Dọn dẹp các file và thư mục không cần thiết."""
    print("🧹 Bắt đầu dọn dẹp...")
    print("=" * 60)
    
    base_dir = Path(__file__).parent
    
    # Danh sách các thư mục cần xóa
    dirs_to_remove = [
        base_dir / "query" / "__pycache__",
        base_dir / "query" / "core" / "__pycache__",
        base_dir / "query" / "medical" / "__pycache__",
        base_dir / "query" / "prompt_templates" / "__pycache__",
        base_dir / "query" / "router" / "__pycache__",
    ]
    
    # Danh sách các file không cần thiết (có thể xóa hoặc giữ tùy ý)
    files_to_remove = [
        # File test cũ
        base_dir / "test.py",
        # File không được sử dụng
        base_dir / "query" / "core" / "env_loader.py",
        # Database connection (đã bỏ database branch)
        base_dir / "database" / "connection.py",
        base_dir / "query" / "store" / "store_pipeline.py",
    ]
    
    removed_dirs = 0
    removed_files = 0
    
    # Xóa thư mục
    print("\n📁 Xóa các thư mục cache...")
    for dir_path in dirs_to_remove:
        if remove_directory(dir_path):
            removed_dirs += 1
    
    # Xóa file
    print("\n📄 Xóa các file không cần thiết...")
    for file_path in files_to_remove:
        if remove_file(file_path):
            removed_files += 1
    
    print("\n" + "=" * 60)
    print(f"✅ Hoàn tất! Đã xóa {removed_dirs} thư mục và {removed_files} file")
    print("=" * 60)
    print("\n💡 Lưu ý:")
    print("   - Các file test (test_*.py) được giữ lại để tham khảo")
    print("   - File .env đã được ignore trong .gitignore")
    print("   - Có thể chạy lại script này bất cứ lúc nào")

if __name__ == "__main__":
    response = input("Bạn có chắc muốn xóa các file và thư mục không cần thiết? (yes/no): ")
    if response.lower() in ['yes', 'y']:
        cleanup()
    else:
        print("Đã hủy.")

