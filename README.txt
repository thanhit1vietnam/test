HƯỚNG DẪN ĐÓNG GÓI PC TECH TOOL PRO THÀNH FILE .EXE
===================================================

1. Giải nén toàn bộ thư mục này ra một nơi dễ tìm trên máy Windows (VD: Desktop).
2. Đảm bảo máy đã cài Python 3.10 trở lên (có tick 'Add Python to PATH').
3. Nhấn đúp chuột vào file: build_exe.bat
4. Chờ khoảng 1-2 phút để tự động cài thư viện và đóng gói.
5. Khi xong, thư mục 'dist' sẽ tự mở ra với file:
      PC_Tech_Tool_Pro.exe

Lưu ý:
- File .exe đã được gắn cờ --uac-admin nên khi mở trên bất kỳ máy Windows nào sẽ tự động hiện cửa sổ xin quyền Administrator.
- Nếu muốn gắn biểu tượng riêng, đặt file icon.ico cùng thư mục và thêm tham số --icon=icon.ico vào dòng PyInstaller trong build_exe.bat.
