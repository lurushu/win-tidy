# win-tidy

Windows'ta **neyin yer kapladığını** ve **açılışta neyin çalıştığını** gösteren küçük bir araç.
İlk sürüm salt okunurdur: hiçbir dosyayı silmez, hiçbir ayarı değiştirmez. Ek paket gerektirmez (Python 3.11+).

## Kullanım

```powershell
python -m wintidy disk C:\Projeler
```

```powershell
python -m wintidy startup
```

`disk` geçici dosyaları, pip ve npm önbelleklerini ve verdiğiniz klasörlerdeki yeniden üretilebilen
klasörleri (`node_modules`, sanal ortamlar, Maven/Cargo çıktıları) büyükten küçüğe listeler.
Bir klasör yalnızca işaret dosyası varsa (`package.json`, `pyvenv.cfg`, `pom.xml` ...) sayılır.
OneDrive'da yalnızca bulutta duran dosyalar diskte yer kaplamadığı halde boyuta dahil görünür.

`startup` Run kayıt anahtarlarını ve Başlangıç klasörlerini listeler.

## Test

```powershell
python -m pip install pytest
```

```powershell
python -m pytest
```
