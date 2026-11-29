# Kori — koneksi Blender MCP lokal

- Executable: `D:\tools\blender-4.5.17-windows-x64\blender.exe` — Blender 4.5.17 LTS.
- GUI yang diluncurkan: PID `8492`; scene awal `D:\PLER\video\kori\blender\kori.blend`.
- Addon terpasang: `C:\Users\Dimas Sawaludin\AppData\Roaming\Blender Foundation\Blender\4.5\scripts\addons\blender_mcp.py`.
- Addon 2.0, protokol 17; SHA256 `77113DDD0BC67BE75E61F2B723C5D4E2FDA58E01EA207F65B03441F9D995371C`.
- Endpoint: TCP JSON `127.0.0.1:9876`, hanya loopback. Ini socket addon Blender MCP, bukan endpoint HTTP/MCP transport DSH. Konfigurasi DSH tidak diubah.
- Telemetry false; update check dimatikan pada proses ini. Tidak mengunduh kode. Jalur startup, listener, dispatch, registrasi, update check dibaca sebelum launch.
- Tidak menyimpan scene atau preferences; model, script build dan viewer tidak diubah.

## Verifikasi

Lima request `ping` dan lima request `get_scene_info` berturut-turut sukses. Scene awal `Scene`: 80 objek, 16 material, termasuk Kori_Head, Kori_HairCap, Kori_Hair. Query `get_addon_info` mengonfirmasi Blender 4.5.17 LTS/protokol 17; `get_telemetry_consent` mengembalikan false. Helper Python juga diuji lima ping serta query scene dan addon.

## Mengirim perintah

```powershell
$py = "C:\Users\Dimas Sawaludin\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py "D:\PLER\video\kori\blender\mcp-setup\mcp_client.py" get_scene_info
& $py "D:\PLER\video\kori\blender\mcp-setup\mcp_client.py" get_addon_info
```

Protokol request tanpa newline wajib: `{"type":"get_scene_info","params":{}}`. Tunggu satu JSON response lengkap; socket tetap terbuka. Helper menggunakan timeout dan batas response 32 MiB. `execute_code` menerima `params.code`; jangan kirim build/save yang belum ditinjau.

## Membuka ulang setelah GUI ditutup

Pastikan tidak ada GUI Blender/scene belum tersimpan dan tidak ada listener 9876 sebelum meluncurkan. Tidak perlu mematikan instance batch render terpisah.

```powershell
$env:BLENDERMCP_NO_UPDATE_CHECK = "1"
& "D:\tools\blender-4.5.17-windows-x64\blender.exe" --disable-autoexec "D:\PLER\video\kori\blender\kori.blend" --python "D:\PLER\video\kori\blender\mcp-setup\start_local_mcp.py"
```

Jangan pakai `--background`: addon membutuhkan main-thread GUI timer. Bootstrap menolak addon bila hash berubah, mengaktifkan hanya loopback, dan tidak melakukan save. PID di atas merupakan bukti peluncuran sesi, bukan PID tetap untuk peluncuran berikutnya.
